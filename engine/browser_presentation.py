"""Private HTTP transport for the same controlled browser used by the local viewer."""
import asyncio
import hmac
import json
import re
import time

from fastapi import Request
from fastapi.responses import JSONResponse, Response


class Presentation:
    def __init__(self, owner):
        self.owner = owner
        self.frame = b''
        self.sequence = 0
        self.expires = 0
        self.last_poll = time.monotonic()
        self.state = 'starting'
        self.actions = asyncio.Queue(maxsize=8)
        self.task = None
        self.closed = asyncio.Event()

    async def send_json(self, event):
        if self.closed.is_set():
            return
        self.state = event['state']
        if self.state == 'ready':
            self.expires = time.monotonic() + event['seconds']

    async def send_bytes(self, frame):
        if self.closed.is_set():
            return
        self.sequence += 1
        self.frame = frame

    async def receive_text(self):
        return await self.actions.get()

    def poll(self, after):
        now = time.monotonic()
        self.last_poll = now
        if self.state == 'ready' and self.frame and self.sequence > after:
            return Response(self.frame, media_type='image/jpeg', headers={
                'X-AmanLink-Frame': str(self.sequence),
                'X-AmanLink-Seconds': str(max(0, int(self.expires - now))),
            })
        return JSONResponse({'state': self.state})

    async def wait_for_close(self):
        while not self.closed.is_set() and time.monotonic() - self.last_poll < 15:
            try:
                await asyncio.wait_for(self.closed.wait(), timeout=1)
            except TimeoutError:
                pass


def register_presentation(app, secret, local_request, capacity, deadline, stream, validate_action):
    active = None
    next_start = 0

    async def render(view):
        worker = asyncio.create_task(stream(view, deadline))
        monitor = asyncio.create_task(view.wait_for_close())
        try:
            async with asyncio.timeout(95):
                done, _ = await asyncio.wait([worker, monitor], return_when=asyncio.FIRST_COMPLETED)
                if worker in done:
                    worker.result()
        except (TimeoutError, asyncio.CancelledError):
            view.state = 'ended'
        except Exception:
            view.state = 'unavailable'
        finally:
            for task in (worker, monitor):
                if not task.done():
                    task.cancel()
            await asyncio.gather(worker, monitor, return_exceptions=True)
            view.frame = b''
            while not view.actions.empty():
                view.actions.get_nowait()
            if view.state in ('starting', 'ready'):
                view.state = 'ended'
            capacity.release()

    @app.post('/presentation')
    async def control(request: Request):
        nonlocal active, next_start
        authorization = request.headers.get('authorization', '').encode('utf-8')
        if not secret or not local_request(request) or not hmac.compare_digest(authorization, b'Bearer ' + secret):
            return JSONResponse({'state': 'unavailable'}, status_code=403)
        try:
            body = await request.body()
            fields = json.loads(body) if len(body) <= 2048 else None
        except ValueError:
            fields = None
        if not isinstance(fields, dict):
            return JSONResponse({'state': 'invalid'}, status_code=422)
        owner, command = fields.get('owner'), fields.get('command')
        if not isinstance(owner, str) or not re.fullmatch(r'[a-f0-9]{64}', owner):
            return JSONResponse({'state': 'invalid'}, status_code=422)
        mine = active is not None and hmac.compare_digest(active.owner, owner)
        if command == 'begin':
            if mine and not active.task.done():
                return JSONResponse({'state': active.state})
            if capacity.locked() or next_start > time.monotonic():
                return JSONResponse({'state': 'busy'}, status_code=409)
            if deadline <= time.monotonic() + 15:
                return JSONResponse({'state': 'unavailable'}, status_code=503)
            await capacity.acquire()
            next_start = time.monotonic() + 8
            active = Presentation(owner)
            active.task = asyncio.create_task(render(active))
            return JSONResponse({'state': 'starting'}, status_code=202)
        if not mine:
            return JSONResponse({'state': 'ended'}, status_code=404)
        if command == 'poll':
            after = fields.get('after')
            if type(after) is int and 0 <= after <= 10000:
                return active.poll(after)
        if command == 'end':
            active.closed.set()
            active.frame = b''
            active.state = 'ended'
            return JSONResponse({'state': 'ended'})
        if command == 'input' and active.state == 'ready':
            raw = json.dumps(fields.get('action'), ensure_ascii=True)
            try:
                validate_action(raw)
                active.actions.put_nowait(raw)
            except asyncio.QueueFull:
                return JSONResponse({'state': 'busy'}, status_code=429)
            except (ValueError, OverflowError):
                return JSONResponse({'state': 'invalid'}, status_code=422)
            return Response(status_code=204)
        return JSONResponse({'state': 'invalid'}, status_code=422)
