"""Standalone Windows loopback demo for one authored browser page."""
import asyncio
import argparse
import hmac
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse, Response
from jinja2 import Environment

from browser_presentation import register_presentation
from core.browser_demo_status import BROWSER_DEMO_BLOCKED
from core.browser_stream import FIXTURE, SESSION_SECONDS, VIEWPORT, decode_action, stream_fixture
from core.resource_limits import Limits, MachineGate, MIB, ProcessJob, ResourceUnavailable, available_memory, worker_environment


HOST = '127.0.0.1'
PORT = 8765
ORIGIN = f'http://{HOST}:{PORT}'
VIEWER_PARENTS = ('http://127.0.0.1:8080', 'http://localhost:8080')


async def stream_session(socket, deadline):
    edge = Path(os.environ['ProgramFiles(x86)']) / 'Microsoft' / 'Edge' / 'Application' / 'msedge.exe'
    await stream_fixture(socket, deadline, executable_path=edge, environment=worker_environment())


def create_demo(deadline=float('inf'), *, presentation_key=b''):
    app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)
    token = secrets.token_urlsafe(32)
    session = asyncio.Lock()
    path = Path(__file__).resolve().parents[1] / 'flask_web' / 'templates' / 'sandbox_viewer.html'
    template = Environment(autoescape=True).from_string(path.read_text(encoding='utf-8'))

    def local_request(request):
        return request.client is not None and request.client.host == HOST and request.headers.get('host') == f'{HOST}:{PORT}'

    if presentation_key:
        register_presentation(app, presentation_key, local_request, session, deadline, stream_session, decode_action)

    @app.get('/ready')
    async def readiness(request: Request):
        if not local_request(request) or deadline <= time.monotonic() + 15:
            return Response(status_code=503, headers={'Cache-Control': 'no-store'})
        return Response(status_code=204, headers={'X-AmanLink-Viewer': 'controlled-loopback', 'Cache-Control': 'no-store'})

    @app.get('/sandbox-viewer.js')
    async def viewer_script(request: Request):
        if not local_request(request):
            return Response(status_code=403)
        return FileResponse(path.parent.parent / 'static' / 'js' / 'sandbox-viewer.js', media_type='text/javascript',
                            headers={'Cache-Control': 'no-store'})

    @app.get('/')
    async def viewer(request: Request):
        if not local_request(request):
            return HTMLResponse(status_code=403)
        mode = request.query_params.get('embed')
        embedded = mode in ('ar', 'en')
        locale = 'en' if mode == 'en' else 'ar'
        direction = 'ltr' if locale == 'en' else 'rtl'
        parents = VIEWER_PARENTS if embedded else ()
        html = (f'<!doctype html><html lang="{locale}" dir="{direction}"><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width, initial-scale=1">'
                '<title>AmanLink · Browser demo</title><script defer src="/sandbox-viewer.js"></script>'
                '<body style="margin:0;background:#0a130d;color:#e8f6e9">'
                + template.render(sandbox_token=token, parents=parents, locale=locale, direction=direction)
                + '</body></html>')
        frame_sources = ' '.join(parents) if parents else "'none'"
        return HTMLResponse(html, headers={'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer',
                                          'Content-Security-Policy': f"frame-ancestors {frame_sources}; base-uri 'none'"})

    @app.websocket('/ws/sandbox')
    async def sandbox(socket: WebSocket):
        if (not socket.client or socket.client.host != HOST or socket.headers.get('origin') != ORIGIN
                or socket.headers.get('host') != f'{HOST}:{PORT}'):
            await socket.close(code=1008)
            return
        await socket.accept()
        try:
            presented = await asyncio.wait_for(socket.receive_text(), 3)
            if not presented.isascii() or not hmac.compare_digest(presented, token):
                await socket.close(code=1008)
                return
            if session.locked():
                await socket.send_json({'state': 'busy'})
                await socket.close(code=1013)
                return
            async with session:
                try:
                    async with asyncio.timeout(SESSION_SECONDS + 20):
                        await stream_session(socket, deadline)
                except TimeoutError:
                    await socket.send_json({'state': 'ended'})
                except (ValueError, KeyError, OverflowError):
                    await socket.close(code=1008)
                    return
            await socket.close()
        except WebSocketDisconnect:
            return
        except TimeoutError:
            await socket.close(code=1008)
        except Exception:
            await socket.send_json({'state': 'unavailable'})
            await socket.close(code=1011)

    return app


def run_demo(lease, memory_mib):
    limits = Limits(memory_mib=memory_mib, reserve_mib=256, timeout_seconds=lease)
    required = (limits.memory_mib + limits.reserve_mib) * MIB
    with MachineGate():
        memory = available_memory()
        if min(memory['available_bytes'], memory['commit_available_bytes']) < required:
            raise ResourceUnavailable('memory')
        job = ProcessJob(limits, max_processes=16)
        child = None
        try:
            deadline = time.monotonic() + lease
            environment = worker_environment()
            environment['ProgramFiles(x86)'] = os.environ['ProgramFiles(x86)']
            if key := os.environ.get('AMANLINK_PRESENTATION_KEY'):
                environment['AMANLINK_PRESENTATION_KEY'] = key
            child = subprocess.Popen([sys.executable, '-B', '-m', 'sandbox_ws', '--_worker'], stdin=subprocess.PIPE,
                                     env=environment, cwd=Path(__file__).resolve().parent)
            job.assign(child)
            child.stdin.write(f'{deadline}\n'.encode('ascii'))
            child.stdin.close()
            print(f'{ORIGIN}/ ({lease}s local demo lease)', flush=True)
            peak_rss = 0
            while child.poll() is None and time.monotonic() < deadline:
                peak_rss = max(peak_rss, job.resident_bytes())
                time.sleep(.25)
            print(json.dumps({**job.metrics(), 'sampled_peak_rss_bytes': peak_rss}), flush=True)
        finally:
            job.close()
            if child is not None:
                if child.poll() is None:
                    child.kill()
                child.wait(timeout=5)


if __name__ == '__main__':
    if sys.argv[1:] == ['--_worker']:
        import uvicorn
        lease_deadline = float(sys.stdin.buffer.readline(32))
        if not time.monotonic() < lease_deadline <= time.monotonic() + 120:
            sys.exit(1)
        presentation_key = os.environ.pop('AMANLINK_PRESENTATION_KEY', '').encode('ascii')
        uvicorn.run(create_demo(lease_deadline, presentation_key=presentation_key), host=HOST, port=PORT, proxy_headers=False, access_log=False,
                    log_level='error', ws='websockets', ws_max_size=2048, ws_max_queue=4, ws_per_message_deflate=False)
    else:
        parser = argparse.ArgumentParser(description='Run the authored loopback browser demo.')
        parser.add_argument('--lease', type=int, default=120, help='Whole demo lifetime (15 to 120 seconds).')
        parser.add_argument('--memory-mib', type=int, choices=(512, 768), default=768, help='Job commitment cap.')
        options = parser.parse_args()
        if not 15 <= options.lease <= 120:
            parser.error('--lease must be between 15 and 120 seconds')
        try:
            run_demo(options.lease, options.memory_mib)
        except ResourceUnavailable as error:
            print(f"{error.detail['en']} / {error.detail['ar']}", file=sys.stderr)
            sys.exit(BROWSER_DEMO_BLOCKED.get(error.code, 1))
