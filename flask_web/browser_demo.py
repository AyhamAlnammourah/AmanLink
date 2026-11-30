"""Start the existing controlled viewer from the direct Windows loopback page."""
from http.client import HTTPConnection, HTTPException
import os
from pathlib import Path
import subprocess
import sys
from threading import Lock
from time import monotonic

from engine.core.browser_demo_status import BROWSER_DEMO_BLOCKED
from engine.core.resource_limits import worker_environment


LOCAL_ORIGINS = {'http://127.0.0.1:8080/', 'http://localhost:8080/'}
PROXY_HEADERS = ('Forwarded', 'X-Forwarded-For', 'X-Forwarded-Host', 'X-Forwarded-Proto')
EXIT_STATES = {code: state for state, code in BROWSER_DEMO_BLOCKED.items()}


def direct_loopback(request):
    return (request.remote_addr == '127.0.0.1' and request.host_url in LOCAL_ORIGINS
            and not any(header in request.headers for header in PROXY_HEADERS))


def viewer_ready():
    connection = HTTPConnection('127.0.0.1', 8765, timeout=.25)
    try:
        connection.request('GET', '/ready')
        response = connection.getresponse()
        return response.status == 204 and response.getheader('X-AmanLink-Viewer') == 'controlled-loopback'
    except (OSError, HTTPException):
        return False
    finally:
        connection.close()


class LocalBrowserDemo:
    def __init__(self, presentation_key=''):
        self.lock = Lock()
        self.process = None
        self.presentation_key = presentation_key
        self.next_attempt = 0

    def status(self):
        if viewer_ready():
            return 'ready'
        if self.process is None:
            return 'unavailable'
        exit_status = self.process.poll()
        return 'starting' if exit_status is None else EXIT_STATES.get(exit_status, 'unavailable')

    def start(self):
        with self.lock:
            state = self.status()
            if state in ('starting', 'ready') or monotonic() < self.next_attempt:
                return state
            environment = worker_environment()
            installation = os.environ.get('ProgramFiles(x86)')
            if os.name != 'nt' or not installation:
                return 'unavailable'
            environment['ProgramFiles(x86)'] = installation
            if self.presentation_key:
                environment['AMANLINK_PRESENTATION_KEY'] = self.presentation_key
            try:
                self.process = subprocess.Popen(
                    [sys.executable, '-B', '-m', 'sandbox_ws', '--memory-mib', '512'],
                    cwd=Path(__file__).resolve().parents[1] / 'engine', env=environment,
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
            except OSError:
                return 'unavailable'
            self.next_attempt = monotonic() + 8
            return 'starting'
