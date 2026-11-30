"""Same-origin admission and bounded forwarding for the committee preview."""
import secrets
import time
from urllib.parse import urlsplit

import httpx
from flask import Response, abort, jsonify, request

from .browser_demo import LocalBrowserDemo
from .scan_jobs import scan_owner
from .upload_privacy import PRESENTATION_PATH, PRESENTATION_REQUEST_LIMIT


PRIVATE_ENDPOINT = 'http://127.0.0.1:8765/presentation'
COMMAND_KEYS = {
    'start': {'command'}, 'connect': {'command'}, 'poll': {'command', 'after'},
    'input': {'command', 'action'}, 'end': {'command'},
}


def presentation_settings(origin, until):
    try:
        url = urlsplit(origin or '')
        expiry = int(until or 0)
        if (url.scheme == 'https' and url.hostname and origin == f'https://{url.hostname}'
                and time.time() < expiry <= time.time() + 3 * 86400):
            return origin, url.hostname, expiry
    except (TypeError, ValueError):
        pass
    return '', '', 0


def register_browser_preview(app, csrf_valid):
    origin, host, expiry = presentation_settings(app.config['PRESENTATION_ORIGIN'], app.config['PRESENTATION_UNTIL'])
    key = secrets.token_urlsafe(32) if host else ''
    local = LocalBrowserDemo(key)

    def allowed():
        # The tunnel terminates HTTPS. Mutations also require the exact HTTPS Origin and signed session.
        return bool(host) and time.time() < expiry and request.host == host and request.remote_addr == '127.0.0.1'

    @app.post(PRESENTATION_PATH)
    def presentation_command():
        if not allowed():
            abort(404)
        if not request.is_json or request.headers.get('Origin') != origin or not csrf_valid():
            abort(403)
        request.max_content_length = PRESENTATION_REQUEST_LIMIT
        fields = request.get_json(silent=True)
        command = fields.get('command') if isinstance(fields, dict) else None
        if not isinstance(command, str) or command not in COMMAND_KEYS or set(fields) != COMMAND_KEYS[command]:
            return jsonify(state='invalid'), 422
        if command in ('start', 'connect'):
            state = local.start() if command == 'start' else local.status()
            if state != 'ready':
                return jsonify(state=state, booting=state == 'starting'), 202 if state == 'starting' else 503
            fields['command'] = 'begin'
        try:
            with httpx.Client(timeout=1.25, trust_env=False) as client:
                reply = client.post(PRIVATE_ENDPOINT, headers={'Authorization': 'Bearer ' + key},
                                    json={**fields, 'owner': scan_owner()})
            if reply.headers.get('Content-Type') == 'image/jpeg':
                headers = {name: reply.headers[name] for name in ('X-AmanLink-Frame', 'X-AmanLink-Seconds')}
                return Response(reply.content, mimetype='image/jpeg', headers=headers)
            if reply.status_code == 204:
                return Response(status=204)
            return jsonify(state=reply.json()['state']), reply.status_code
        except (httpx.HTTPError, KeyError, TypeError, ValueError):
            return jsonify(state='unavailable'), 503

    return local
