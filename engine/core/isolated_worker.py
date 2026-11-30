"""Bounded client for a separately configured, TLS-authenticated controlled worker."""
import http.client
import ipaddress
import json
import os
import ssl
import time
from urllib.parse import urlsplit

from core.controlled_lab import FIXTURE_IDS
from core.resource_limits import ResourceUnavailable, execute


def configured_endpoint():
    value = os.environ.get('AMANLINK_X_WORKER_ENDPOINT', '')
    secret = os.environ.get('AMANLINK_X_WORKER_SECRET', '')
    try:
        parsed = urlsplit(value)
        if parsed.scheme != 'https' or parsed.path not in ('', '/') or parsed.query or parsed.fragment \
                or parsed.username or parsed.password or len(secret) < 32 or parsed.port == 0:
            raise ValueError('Invalid worker configuration')
        address = ipaddress.ip_address(parsed.hostname or '')
        networks = (ipaddress.ip_network('10.0.0.0/8'), ipaddress.ip_network('172.16.0.0/12'),
                    ipaddress.ip_network('192.168.0.0/16'), ipaddress.ip_network('fc00::/7'))
        if not any(address.version == net.version and address in net for net in networks):
            raise ValueError('Not an approved private worker address')
        port = parsed.port or 443
    except ValueError:
        raise ResourceUnavailable('unavailable') from None
    return str(address), port, secret


def run_controlled(fixture_id, exercise_identity, worker_consent):
    if fixture_id not in FIXTURE_IDS or worker_consent is not True or type(exercise_identity) is not bool:
        raise ResourceUnavailable('invalid_input')
    host, port, secret = configured_endpoint()
    outcome = execute('isolated_client', {'host': host, 'port': port, 'secret': secret,
        'ca_file': os.environ.get('AMANLINK_X_WORKER_CA_FILE') or None,
        'fixture_id': fixture_id, 'exercise_identity': exercise_identity})
    return outcome.data


def fetch_controlled(payload):
    host, port, secret = payload['host'], payload['port'], payload['secret']
    fixture_id, exercise_identity = payload['fixture_id'], payload['exercise_identity']
    try:
        context = ssl.create_default_context(cafile=payload['ca_file'])
        body = json.dumps({'mode': 'isolated_controlled', 'fixture_id': fixture_id,
                           'exercise_identity': exercise_identity}).encode('utf-8')
        deadline = time.monotonic() + 90
        connection = http.client.HTTPSConnection(host, port, timeout=90, context=context)
        try:
            connection.request('POST', '/run', body=body,
                               headers={'Authorization': 'Bearer ' + secret, 'Content-Type': 'application/json'})
            response = connection.getresponse()
            if response.status != 200:
                raise ResourceUnavailable('unavailable')
            output = bytearray()
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise ResourceUnavailable('timeout')
                if connection.sock:
                    connection.sock.settimeout(remaining)
                chunk = response.read1(4096)
                if not chunk:
                    break
                output.extend(chunk)
                if len(output) > 128 * 1024:
                    raise ResourceUnavailable('output_limit')
            result = json.loads(output)
        finally:
            connection.close()
        if not isinstance(result, dict) or result.get('status') != 'ok' \
                or result.get('origin') != 'real_isolated_execution' \
                or result.get('fixture_id') != fixture_id or result.get('qualification_passed') is not True:
            raise ResourceUnavailable('unavailable')
        return project_result(result['result'], fixture_id, exercise_identity)
    except ResourceUnavailable:
        raise
    except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException):
        raise ResourceUnavailable('unavailable') from None


def project_result(data, fixture_id, exercise_identity):
    from core.controlled_lab import analyze_fixture
    base = analyze_fixture(fixture_id, True, False)
    details = data['details']
    if details['origin'] != 'real_isolated_execution' or details['fixture_id'] != fixture_id \
            or data['analysis']['rules_sha256'] != base['analysis']['rules_sha256']:
        raise ResourceUnavailable('unavailable')
    timeline = details['timeline']
    checks = details['isolated_browser']['qualification_checks']
    expected_checks = {'only_loopback', 'no_shared_filesystem', 'no_guest_swap', 'unprivileged', 'native_egress_blocked'}
    if not isinstance(checks, dict) or set(checks) != expected_checks or any(value is not True for value in checks.values()) \
            or not isinstance(timeline, list) or not 1 <= len(timeline) <= 200:
        raise ResourceUnavailable('unavailable')
    safe_events = []
    allowed = blocked = filled = 0
    for event in timeline:
        name = event['event']
        if name not in ('form_inspected', 'identity_fields_filled', 'submission_allowed', 'submission_blocked') \
                or event.get('form') != 1:
            raise ResourceUnavailable('unavailable')
        safe = {'event': name, 'form': 1}
        if name in ('form_inspected', 'identity_fields_filled'):
            count = event.get('field_count')
            if type(count) is not int or not 0 <= count <= 256:
                raise ResourceUnavailable('unavailable')
            safe['field_count'] = count
            if name == 'identity_fields_filled':
                if not exercise_identity:
                    raise ResourceUnavailable('unavailable')
                filled += count
        else:
            reason = event.get('reason')
            if reason not in ('allowed', 'unexpected_destination', 'insecure_sensitive_submission', 'unsupported_method'):
                raise ResourceUnavailable('unavailable')
            if (name == 'submission_allowed') != (reason == 'allowed'):
                raise ResourceUnavailable('unavailable')
            if base['evidence'][0]['signal'] != 'controlled_' + reason:
                raise ResourceUnavailable('unavailable')
            safe.update(reason=reason, sensitive_fields=event.get('sensitive_fields') is True)
            allowed += name == 'submission_allowed'
            blocked += name == 'submission_blocked'
        safe_events.append(safe)
    if exercise_identity and (filled == 0 or allowed + blocked != 1):
        raise ResourceUnavailable('unavailable')
    if not exercise_identity and allowed + blocked:
        raise ResourceUnavailable('unavailable')
    metrics = data['resource_metrics']
    seconds, resident = metrics['elapsed_seconds'], metrics['sampled_peak_tree_rss_bytes']
    if type(seconds) not in (int, float) or not 0 <= seconds <= 95 \
            or type(resident) is not int or not 0 < resident <= 3 * 1024**3:
        raise ResourceUnavailable('unavailable')
    base['details'].update(origin='real_isolated_execution', timeline=safe_events,
        ghost_identity={'exercised': exercise_identity, 'generated_field_count': filled},
        protection={'dispatch_count': allowed, 'received_field_count': filled if allowed else 0, 'blocked_count': blocked},
        isolated_browser={'status': 'ok', 'mode': 'isolated_controlled', 'qualification_checks': checks})
    if blocked and filled:
        base['threat_level'] = 'potential_threat'
    for item in base['evidence']:
        item['origin'] = 'real_isolated_execution'
    base['resource_metrics'] = {'elapsed_seconds': seconds, 'sampled_peak_tree_rss_bytes': resident}
    return base
