"""Controlled browser runner inside the disposable Linux guest only."""
import json
import os
from pathlib import Path
import socket
import sys
import time


def qualification():
    interfaces = sorted(path.name for path in Path('/sys/class/net').iterdir())
    mounts = Path('/proc/mounts').read_text()
    swaps = Path('/proc/swaps').read_text().strip().splitlines()
    no_network = False
    try:
        with socket.create_connection(('192.0.2.1', 80), timeout=.5):
            pass
    except OSError:
        no_network = True
    return {'only_loopback': interfaces == ['lo'], 'no_shared_filesystem': ' virtiofs ' not in mounts and ' 9p ' not in mounts,
            'no_guest_swap': len(swaps) == 1, 'unprivileged': os.geteuid() != 0, 'native_egress_blocked': no_network}


def run(payload):
    from playwright.sync_api import sync_playwright
    from core.controlled_lab import (FIXTURE_IDS, Form, POLICY_VERSION, action_decision, analyze_fixture, make_identity)
    from core.attack_reasoning import reason_from_evidence
    if payload.get('mode') != 'isolated_controlled' or payload.get('fixture_id') not in FIXTURE_IDS:
        raise ValueError('Controlled fixtures only')
    checks = qualification()
    if not all(checks.values()):
        raise RuntimeError('Guest qualification failed')
    fixture_id = payload['fixture_id']
    root = Path(__file__).resolve().parent / 'engine'
    fixture = json.loads((root / 'lab_fixtures' / (fixture_id + '.json')).read_text())
    result = analyze_fixture(fixture_id, True, False)
    timeline = []
    allowed = blocked = filled = 0
    start = time.monotonic()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, chromium_sandbox=True,
                                              args=['--disable-quic', '--disable-dev-shm-usage'])
        try:
            context = browser.new_context(accept_downloads=False, service_workers='block')
            page = context.new_page()
            page.set_default_timeout(5000)

            def route_request(route):
                nonlocal allowed, blocked
                request = route.request
                if request.is_navigation_request() and request.url == fixture['base'] and request.method == 'GET':
                    route.fulfill(status=200, content_type='text/html', body=fixture['html'])
                    return
                if request.is_navigation_request() and request.frame == page.main_frame:
                    form = Form(request.url, request.method.lower(), ['password'])
                    decision = action_decision(form, fixture['base'])
                    timeline.append({'event': 'submission_allowed' if decision['allowed'] else 'submission_blocked',
                                     'form': 1, 'reason': decision['reason'], 'sensitive_fields': True})
                    if decision['allowed']:
                        allowed += 1
                        route.fulfill(status=200, content_type='text/plain', body='Controlled action received')
                    else:
                        blocked += 1
                        route.abort()
                    return
                route.abort()

            context.route('**/*', route_request)
            page.goto(fixture['base'], wait_until='domcontentloaded')
            fields = page.locator('form input')
            timeline.append({'event': 'form_inspected', 'form': 1, 'field_count': fields.count()})
            if payload.get('exercise_identity') is True:
                kinds = [fields.nth(index).get_attribute('type') or 'text' for index in range(fields.count())]
                identity = make_identity(kinds)
                try:
                    for index, value in enumerate(identity):
                        fields.nth(index).fill(value)
                    filled = len(identity)
                    timeline.append({'event': 'identity_fields_filled', 'form': 1, 'field_count': filled})
                    try:
                        page.locator('form button[type=submit]').click(timeout=5000)
                    except Exception:
                        if not blocked:
                            raise
                finally:
                    identity.clear()
        finally:
            browser.close()
    result['details'].update(origin='real_isolated_execution', timeline=timeline,
        ghost_identity={'exercised': bool(payload.get('exercise_identity')), 'generated_field_count': filled},
        protection={'dispatch_count': allowed, 'received_field_count': filled if allowed else 0, 'blocked_count': blocked},
        isolated_browser={'status': 'ok', 'mode': 'isolated_controlled', 'qualification_checks': checks})
    if blocked and filled:
        result['threat_level'] = 'potential_threat'
    for evidence in result['evidence']:
        evidence['origin'] = 'real_isolated_execution'
    result['details']['reasoning'] = reason_from_evidence(result['evidence'])
    result['resource_metrics'] = {'elapsed_seconds': round(time.monotonic() - start, 6)}
    return {'status': 'ok', 'origin': 'real_isolated_execution', 'fixture_id': fixture_id,
            'qualification_passed': all(checks.values()), 'result': result}


def main():
    engine = Path(__file__).resolve().parent / 'engine'
    sys.path.insert(0, str(engine))
    print('AMANLINK_READY', flush=True)
    try:
        payload = json.loads(sys.stdin.buffer.readline(1025))
        result = run(payload)
    except Exception:
        result = {'status': 'unavailable', 'qualification_passed': False}
    print('AMANLINK_RESULT ' + json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
