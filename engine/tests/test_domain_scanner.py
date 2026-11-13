"""Recorded public RDAP metadata plus labelled mutations; no vendor results in production."""
import copy
import json
import os
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import httpx

from core.domain_scanner import scan_domain
from core.registration_lookup import (
    BOOTSTRAP_TTL, BOOTSTRAP_URL, RESULT_TTL, LookupUnavailable,
    RegistrationLookup, normalize_domain,
)

RECORDED = json.loads((Path(__file__).parent / 'fixtures' / 'rdap_recorded.json').read_text())


class DomainScannerTest(unittest.TestCase):
    def setUp(self):
        self.requests = []
        self.seconds = 0
        self.body = copy.deepcopy(RECORDED['example']['body'])
        self.behavior = {}
        self.client = httpx.Client(transport=httpx.MockTransport(self.respond))
        self.lookup = RegistrationLookup(self.client, clock=lambda: self.seconds)
        self.scanner = patch('core.domain_scanner._lookup', self.lookup)
        self.scanner.start()
        self.addCleanup(self.scanner.stop)
        self.addCleanup(self.client.close)

    def respond(self, request):
        self.requests.append(request)
        if str(request.url) in self.behavior:
            result = self.behavior[str(request.url)]
            if isinstance(result, Exception):
                raise result
            return result
        if str(request.url) == BOOTSTRAP_URL:
            return httpx.Response(200, json=RECORDED['bootstrap']['body'])
        if str(request.url) == RECORDED['example']['provenance']['url']:
            return httpx.Response(200, json=self.body)
        # Minimal HTML constructed from the separately recorded IANA .jo facts.
        if str(request.url).endswith('/jo.html'):
            self.assertTrue(RECORDED['jo']['body']['country_code'])
            return httpx.Response(200, text='<div>Country-code top-level domain</div><div>WHOIS Server</div><div>whois.nic.net.jo</div>')
        if str(request.url).endswith('/test.html'):
            return httpx.Response(200, text='<div>Generic top-level domain</div>')
        return httpx.Response(404)

    def test_recorded_registration_fields_and_bilingual_evidence(self):
        result = scan_domain('https://WWW.Example.com/path')
        self.assertEqual('ok', result['lookup_status'])
        details = result['details']
        self.assertEqual('www.example.com', details['host'])
        self.assertEqual('example.com', details['registered_domain'])
        self.assertEqual('1995-08-14T04:00:00+00:00', details['creation_date'])
        self.assertEqual('2027-08-13T04:00:00+00:00', details['expiration_date'])
        self.assertEqual('2026-08-14T08:01:43+00:00', details['last_changed'])
        self.assertEqual('RESERVED-Internet Assigned Numbers Authority', details['registrar'])
        self.assertEqual(2, len(details['name_servers']))
        self.assertIn('client transfer prohibited', details['status'])
        self.assertEqual('no_warning', result['threat_level'])
        self.assertFalse(details['verdict_available'])
        for item in result['evidence']:
            self.assertTrue(item['explanation']['ar'])
            self.assertTrue(item['explanation']['en'])
            self.assertTrue(item['source'].startswith('https://'))
        self.assertTrue(all(request.extensions['timeout']['read'] == 5 for request in self.requests))

    def test_age_boundaries_are_weak_and_never_create_a_verdict(self):
        now = datetime(2026, 11, 12, 12, tzinfo=timezone.utc)
        for days, expected in [(0, 'newly_registered_30d'), (29, 'newly_registered_30d'),
                               (30, 'newly_registered_90d'), (89, 'newly_registered_90d'), (90, None)]:
            self.lookup.cache.clear()
            self.body['events'] = [{'eventAction': 'registration', 'eventDate': (now - timedelta(days=days)).isoformat()}]
            with patch('core.domain_scanner.datetime') as date:
                date.now.return_value = now
                result = scan_domain('example.com')
            signals = [item['signal'] for item in result['evidence']]
            self.assertEqual(days, result['details']['age_days'])
            self.assertEqual('no_warning', result['threat_level'])
            if expected:
                self.assertIn(expected, signals)
            else:
                self.assertFalse(any(signal.startswith('newly_registered') for signal in signals))

    def test_expiration_redaction_and_missing_age_are_not_malicious(self):
        self.body['events'] = [{'eventAction': 'expiration', 'eventDate': (datetime.now(timezone.utc) + timedelta(days=10)).isoformat()}]
        self.body['redacted'] = [{'name': {'type': 'Registrant Email'}, 'method': 'removal'}]
        self.body['entities'].append({'roles': ['registrant'], 'vcardArray': ['vcard', [
            ['email', {}, 'text', 'private-test@example.test'],
        ]]})
        result = scan_domain('example.com')
        signals = {item['signal']: item for item in result['evidence']}
        self.assertIn('age_unavailable', signals)
        self.assertIn('expiring_soon', signals)
        self.assertEqual('neutral', signals['redacted_registration']['strength'])
        self.assertIsNone(result['details']['age_days'])
        self.assertEqual('no_warning', result['threat_level'])
        self.assertNotIn('private-test@example.test', json.dumps(self.lookup._cached(('domain', 'example.com'))))

    def test_invalid_and_future_events_do_not_invent_an_age(self):
        for date in ('not-a-date', '2999-01-01T00:00:00Z'):
            self.lookup.cache.clear()
            self.body['events'] = [{'eventAction': 'registration', 'eventDate': date}]
            result = scan_domain('example.com')
            self.assertIsNone(result['details']['age_days'])
            self.assertIn('age_unavailable', [item['signal'] for item in result['evidence']])

    def test_results_cache_one_hour_bootstrap_twenty_four_hours(self):
        self.assertFalse(scan_domain('example.com')['details']['cache_hit'])
        self.assertTrue(scan_domain('www.example.com')['details']['cache_hit'])
        self.assertEqual(2, len(self.requests))
        self.seconds = RESULT_TTL + 1
        self.assertFalse(scan_domain('example.com')['details']['cache_hit'])
        self.assertEqual(3, len(self.requests))
        self.seconds = BOOTSTRAP_TTL + 1
        scan_domain('example.com')
        self.assertEqual(5, len(self.requests))
        cached = self.lookup._cached(('domain', 'example.com'))
        self.assertNotIn('entities', cached)
        self.assertNotIn('vcardArray', cached)

    def test_failure_statuses_do_not_fall_back_to_whois(self):
        url = RECORDED['example']['provenance']['url']
        for response, reason in [
            (httpx.Response(404), 'not_found'),
            (httpx.Response(429, headers={'Retry-After': '30'}), 'rate_limited'),
            (httpx.Response(500), 'network_error'),
            (httpx.Response(200, json={}), 'invalid_response'),
            (httpx.ReadTimeout('test only'), 'timeout'),
        ]:
            self.lookup.cache.clear()
            self.behavior[url] = response
            with patch.object(self.lookup, '_whois') as whois:
                result = scan_domain('example.com')
            whois.assert_not_called()
            self.assertEqual('inconclusive', result['lookup_status'])
            self.assertEqual(reason, result['details']['lookup_reason'])
            self.assertFalse(result['details']['verdict_available'])
            self.assertNotEqual('no_warning', result['threat_level'])

    def test_retry_after_prevents_immediate_retries_then_expires(self):
        url = RECORDED['example']['provenance']['url']
        self.behavior[url] = httpx.Response(429, headers={'Retry-After': '30'})
        result = scan_domain('example.com')
        self.assertEqual(30, result['details']['retry_after_seconds'])
        scan_domain('example.com')
        self.assertEqual(2, len(self.requests))
        self.seconds = 31
        self.behavior.clear()
        self.assertEqual('ok', scan_domain('example.com')['lookup_status'])
        self.assertEqual(3, len(self.requests))

    def test_relative_redirect_is_followed_and_https_downgrade_is_refused(self):
        url = RECORDED['example']['provenance']['url']
        self.behavior[url] = httpx.Response(302, headers={'Location': '/com/v1/domain/EXAMPLE.COM'})
        redirected = 'https://rdap.verisign.com/com/v1/domain/EXAMPLE.COM'
        self.behavior[redirected] = httpx.Response(200, json=self.body)
        self.assertEqual(redirected, scan_domain('example.com')['details']['source'])
        self.lookup.cache.clear()
        self.behavior[url] = httpx.Response(302, headers={'Location': 'http://unsafe.example/domain/example.com'})
        self.assertEqual('insecure_endpoint', scan_domain('example.com')['details']['lookup_reason'])
        self.assertTrue(all(request.url.scheme == 'https' for request in self.requests))

    def test_jo_fallback_requires_discovery_and_never_gTLD(self):
        self.assertFalse(RECORDED['bootstrap']['provenance']['jo_present'])
        with patch.object(self.lookup, '_whois', side_effect=LookupUnavailable('whois_unavailable')) as whois:
            self.assertEqual('inconclusive', scan_domain('dns.jo')['lookup_status'])
            self.assertEqual('whois.nic.net.jo', whois.call_args.args[1]['whois_server'])
        # No match in this filtered fixture; IANA explicitly calls this generic.
        self.behavior['https://www.iana.org/domains/root/db/org.html'] = httpx.Response(200, text='Generic top-level domain')
        self.behavior[BOOTSTRAP_URL] = httpx.Response(200, json={'services': [[['com'], ['https://rdap.verisign.com/com/v1/']]]})
        self.lookup.cache.clear()
        with patch.object(self.lookup, '_whois') as whois:
            result = scan_domain('example.org')
            whois.assert_not_called()
        self.assertEqual('rdap_unavailable', result['details']['lookup_reason'])

    def test_bootstrap_failure_does_not_infer_whois_fallback(self):
        self.behavior[BOOTSTRAP_URL] = httpx.Response(503)
        with patch.object(self.lookup, '_whois') as whois:
            result = scan_domain('dns.jo')
            whois.assert_not_called()
        self.assertEqual('inconclusive', result['lookup_status'])

    def test_whois_socket_timeout_parsing_metadata_and_mismatched_record(self):
        # Constructed protocol fixture for fallback parsing; never a production result.
        wire = (b'Domain Name: example.jo\r\nRegistrar: Example Registrar\r\n'
                b'Creation Date: 2020-01-01T00:00:00Z\r\n'
                b'Registry Expiry Date: 2027-01-01T00:00:00Z\r\n'
                b'Name Server: ns1.example.jo\r\n')
        from unittest.mock import MagicMock
        stream = MagicMock()
        stream.__enter__.return_value = stream
        stream.recv.side_effect = [wire, b'']
        with patch('core.registration_lookup.resolve_public', return_value=['8.8.8.8']), patch('core.registration_lookup.socket.create_connection', return_value=stream) as connect:
            result = self.lookup._whois('example.jo', {'whois_server': 'whois.nic.net.jo'})
        connect.assert_called_once_with(('8.8.8.8', 43), timeout=5)
        stream.settimeout.assert_called_once_with(5)
        self.assertEqual('2020-01-01T00:00:00+00:00', result['creation_date'])
        self.assertEqual('whois', result['lookup_method'])
        self.assertNotIn('text', result)
        stream.recv.side_effect = [wire, b'']
        with patch('core.registration_lookup.resolve_public', return_value=['8.8.8.8']), patch('core.registration_lookup.socket.create_connection', return_value=stream):
            with self.assertRaisesRegex(LookupUnavailable, 'domain_mismatch'):
                self.lookup._whois('different.jo', {'whois_server': 'whois.nic.net.jo'})

    def test_redirect_loop_is_bounded_and_record_mismatch_is_inconclusive(self):
        url = RECORDED['example']['provenance']['url']
        self.behavior[url] = httpx.Response(302, headers={'Location': url})
        self.assertEqual('redirect_limit', scan_domain('example.com')['details']['lookup_reason'])
        self.assertEqual(5, len(self.requests))  # Bootstrap plus four HTTP attempts.
        self.lookup.cache.clear()
        self.body['ldhName'] = 'different.com'
        self.behavior.clear()
        self.assertEqual('domain_mismatch', scan_domain('example.com')['details']['lookup_reason'])

    def test_invalid_authorities_and_ip_addresses_are_rejected_before_network(self):
        for value in ('https://user:password@example.com', '127.0.0.1', 'http://[::1]', 'example.com:99999', 'https://', 'has space.com'):
            with self.subTest(value=value):
                self.assertEqual('invalid_domain', scan_domain(value)['details']['lookup_reason'])
        self.assertEqual([], self.requests)
        self.assertEqual(('xn--bcher-kva.de', 'xn--bcher-kva.de'), normalize_domain('Bücher.de'))


@unittest.skipUnless(os.getenv('AMANLINK_LIVE_RDAP') == '1', 'Opt in with AMANLINK_LIVE_RDAP=1; queries public IANA and example.com')
class LiveDomainTest(unittest.TestCase):
    def test_authoritative_live_rdap(self):
        result = scan_domain('example.com')
        self.assertEqual('ok', result['lookup_status'], result['details'].get('lookup_reason'))
        self.assertEqual('rdap', result['details']['lookup_method'])
        self.assertIsInstance(result['details']['age_days'], int)
        self.assertTrue(result['details']['source'].startswith('https://'))
