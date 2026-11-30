"""Dedicated Linux TLS broker. Only fixed controlled fixtures reach a disposable VM."""
import argparse
import hmac
import http.server
import json
import os
from pathlib import Path
import signal
import ssl
import subprocess
import threading
import time

FIXTURES = ('legitimate', 'cross_origin', 'insecure')
_gate = threading.Lock()


def validate_request(payload):
    if not isinstance(payload, dict) or set(payload) != {'mode', 'fixture_id', 'exercise_identity'} \
            or payload['mode'] != 'isolated_controlled' or payload['fixture_id'] not in FIXTURES \
            or type(payload['exercise_identity']) is not bool:
        raise ValueError('Unsupported controlled request')
    return payload


def qemu_command(image):
    resolved = Path(image).resolve(strict=True)
    if not resolved.is_file() or ',' in str(resolved):
        raise ValueError('Missing immutable worker image')
    return ['qemu-system-x86_64', '-no-user-config', '-nodefaults', '-accel', 'kvm',
            '-m', '2048', '-smp', '2', '-overcommit', 'mem-lock=on',
            '-drive', 'file=' + str(resolved) + ',format=qcow2,readonly=on',
            '-nic', 'none', '-display', 'none', '-monitor', 'none', '-serial', 'stdio', '-no-reboot',
            '-sandbox', 'on,obsolete=deny,elevateprivileges=deny,spawn=deny,resourcecontrol=deny']


def run_vm(image, payload):
    validate_request(payload)
    if os.name != 'posix' or os.geteuid() == 0:
        raise RuntimeError('An unprivileged authorized Linux KVM host is required')
    import fcntl
    gate = open('/run/amanlink-worker/active.lock', 'a+b')
    try:
        fcntl.flock(gate, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BaseException:
        gate.close()
        raise
    try:
        return _run_vm(image, payload)
    finally:
        gate.close()


def _run_vm(image, payload):
    command = qemu_command(image)
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                               env={'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8'}, start_new_session=True, close_fds=True)
    output = bytearray()
    result = []
    failed = threading.Event()
    thread = None
    peak_resident = 0
    started = time.monotonic()
    try:
        def exchange():
            try:
                while line := process.stdout.readline(131073):
                    output.extend(line)
                    if len(output) > 128 * 1024:
                        failed.set()
                        return
                    if line.strip() == b'AMANLINK_READY':
                        process.stdin.write(json.dumps(payload).encode() + b'\n')
                        process.stdin.flush()
                    if line.startswith(b'AMANLINK_RESULT '):
                        result.append(json.loads(line[len(b'AMANLINK_RESULT '):]))
                        return
            except (OSError, ValueError):
                failed.set()

        thread = threading.Thread(target=exchange, daemon=True)
        thread.start()
        deadline = time.monotonic() + 90
        while thread.is_alive() and time.monotonic() < deadline and not failed.is_set():
            try:
                for line in Path('/proc/' + str(process.pid) + '/status').read_text().splitlines():
                    if line.startswith('VmHWM:'):
                        peak_resident = max(peak_resident, int(line.split()[1]) * 1024)
            except (OSError, ValueError):
                pass
            thread.join(timeout=.1)
        if failed.is_set() or not result or result[0].get('qualification_passed') is not True:
            raise RuntimeError('Isolated worker unavailable')
        data = result[0]
        if data.get('fixture_id') != payload['fixture_id'] or data.get('origin') != 'real_isolated_execution':
            raise RuntimeError('Invalid worker result')
        data['result']['resource_metrics'] = {'elapsed_seconds': round(time.monotonic() - started, 6),
                                             'sampled_peak_tree_rss_bytes': peak_resident}
        return data
    finally:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=5)
        if thread is not None and thread.ident is not None:
            thread.join(timeout=2)
        process.stdin.close()
        process.stdout.close()


class Broker(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, body):
        output = json.dumps(body, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(output)))
        self.end_headers()
        self.wfile.write(output)

    def do_POST(self):
        expected = self.server.worker_secret
        provided = self.headers.get('Authorization', '')
        if self.path != '/run' or len(provided) > 1024 or not hmac.compare_digest(provided.encode('utf-8'), ('Bearer ' + expected).encode('utf-8')):
            return self.reply(403, {'status': 'unavailable', 'reason': 'unauthorized'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 1024 or self.headers.get('Transfer-Encoding'):
                raise ValueError('Invalid length')
            self.connection.settimeout(5)
            payload = validate_request(json.loads(self.rfile.read(length)))
        except (ValueError, OSError):
            return self.reply(422, {'status': 'unavailable', 'reason': 'invalid_request'})
        if not _gate.acquire(blocking=False):
            return self.reply(503, {'status': 'unavailable', 'reason': 'busy'})
        try:
            self.reply(200, run_vm(self.server.worker_image, payload))
        except (RuntimeError, OSError, ValueError):
            self.reply(503, {'status': 'unavailable', 'reason': 'isolation_unavailable'})
        finally:
            _gate.release()


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, handler, tls_context, *, max_clients=4, bind_and_activate=True):
        self.tls_context = tls_context
        self.clients = threading.BoundedSemaphore(max_clients)
        super().__init__(address, handler, bind_and_activate=bind_and_activate)

    def process_request(self, request, client_address):
        if not self.clients.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.clients.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            request.settimeout(5)
            # Negotiate TLS in the admitted thread, not in the accept loop.
            secured = self.tls_context.wrap_socket(request, server_side=True)
        except (OSError, ValueError):
            self.shutdown_request(request)
        else:
            super().process_request_thread(secured, client_address)
        finally:
            self.clients.release()

    def handle_error(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--bind', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8443)
    parser.add_argument('--image', required=True)
    parser.add_argument('--certificate', required=True)
    parser.add_argument('--private-key', required=True)
    args = parser.parse_args()
    secret = os.environ.get('AMANLINK_WORKER_SECRET', '')
    if len(secret) < 32:
        raise SystemExit('A dedicated worker credential is required')
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(args.certificate, args.private_key)
    with Server((args.bind, args.port), Broker, context) as server:
        server.worker_secret, server.worker_image = secret, args.image
        server.serve_forever()


if __name__ == '__main__':
    main()
