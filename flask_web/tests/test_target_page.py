import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

from flask_web import create_app
from flask_web.tests.target_fixtures import target_report
from flask_web.target_report import provider_ratio


class TargetPageTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.client = create_app({'TESTING': True, 'SECRET_KEY': 'target-test', 'ENGINE_API_SECRET': 'fixture',
                                  'ACCOUNT_DATABASE': Path(directory.name) / 'test.sqlite'}).test_client()
        self.form = self.client.get('/scan/link')
        with self.client.session_transaction() as session:
            self.csrf = session['csrf']
        self.result = target_report('ipv6')

    def engine_reply(self, status=200):
        return httpx.Response(status, request=httpx.Request('POST', 'http://127.0.0.1:8000/scan/target'), json=self.result)

    def test_tools_navigation_and_bilingual_guest_report(self):
        self.assertEqual(200, self.form.status_code)
        catalog = self.client.get('/tools').data
        self.assertEqual(1, catalog.count(b'href="/scan/link"'))
        self.assertNotIn(b'/tools/target', catalog)
        self.assertNotIn(b'/tools/redirects', catalog)
        self.assertIn('فحص الروابط'.encode(), self.form.data)
        self.assertIn(b'name="target"', self.form.data)
        self.assertIn(b'dir="rtl"', self.form.data)
        with patch('flask_web.httpx.Client') as engine:
            post = engine.return_value.__enter__.return_value.post
            post.return_value = self.engine_reply()
            response = self.client.post('/scan/link', data={'csrf': self.csrf, 'target': '2001:db8::1'})
            self.assertEqual(200, response.status_code)
            self.assertIn('لا يتوفر حكم على الأمان'.encode(), response.data)
            self.assertTrue(post.call_args.args[0].endswith('/scan/target'))
            self.assertEqual({'target': '2001:db8::1', 'http_consent': False, 'dns_consent': False,
                              'reputation_consent': False}, post.call_args.kwargs['json'])
            self.client.post('/language', data={'csrf': self.csrf, 'locale': 'en', 'return_to': '/scan/link'})
            response = self.client.post('/scan/link', data={'csrf': self.csrf, 'target': '2001:db8::1'})
        self.assertIn(b'dir="ltr"', response.data)
        self.assertIn(b'Link Scan', response.data)
        self.assertIn(b'2001:db8::1', response.data)

    def test_json_csrf_shape_and_permission_forwarding(self):
        with patch('flask_web.httpx.Client') as engine:
            rejected = self.client.post('/scan/link', json={'target': 'example.org'})
            self.assertEqual(403, rejected.status_code)
            engine.assert_not_called()
            post = engine.return_value.__enter__.return_value.post
            post.return_value = self.engine_reply()
            response = self.client.post('/scan/link', headers={'X-CSRF-TOKEN': self.csrf},
                                        json={'target': '2001:db8::1', 'http_consent': 'yes', 'dns_consent': True})
        self.assertEqual(self.result, response.get_json())
        self.assertTrue(post.call_args.kwargs['json']['dns_consent'])
        self.assertFalse(post.call_args.kwargs['json']['http_consent'])
        self.assertEqual('no-store', response.headers['Cache-Control'])

    def test_invalid_target_returns_bilingual_error_without_echoing_input(self):
        with patch('flask_web.httpx.Client') as engine:
            engine.return_value.__enter__.return_value.post.return_value = self.engine_reply(422)
            response = self.client.post('/scan/link', data={'csrf': self.csrf, 'target': 'file:///PRIVATE_FIXTURE'},
                                        headers={'Accept': 'application/json'})
        self.assertEqual(422, response.status_code)
        self.assertEqual('invalid', response.get_json()['error'])
        self.assertNotIn(b'PRIVATE_FIXTURE', response.data)

    def test_target_request_body_is_bounded_before_engine_call(self):
        with patch('flask_web.httpx.Client') as engine:
            response = self.client.post('/scan/link', data={'csrf': self.csrf, 'target': 'a' * 40000},
                                        headers={'Accept': 'application/json'})
            engine.assert_not_called()
        self.assertEqual(413, response.status_code)
        self.assertEqual('invalid', response.get_json()['error'])

    def test_retired_entry_points_do_not_duplicate_the_tool(self):
        self.assertEqual('/scan/link', self.client.get('/tools/target').location)
        self.assertEqual('/scan/link', self.client.get('/tools/link').location)
        with patch('flask_web.httpx.Client') as engine:
            self.assertEqual(404, self.client.get('/tools/redirects').status_code)
            self.assertEqual(404, self.client.post('/tools/redirects', data={'csrf': self.csrf}).status_code)
            engine.assert_not_called()
            engine.return_value.__enter__.return_value.post.return_value = self.engine_reply()
            response = self.client.post('/tools/target', headers={'X-CSRF-TOKEN': self.csrf}, json={'target': '2001:db8::1'})
        self.assertEqual(self.result, response.get_json())

    def test_report_shows_observed_hops_and_uses_actual_vendor_counts(self):
        report = target_report('url', 'no_warning')
        report['assessment'] = {'verdict': 'potential_threat', 'coverage': ['local', 'url_reputation'],
                                'evidence': [{'signal': 'fixture_warning', 'source': 'VirusTotal',
                                    'explanation': {'ar': 'مؤشر مرصود من المزوّد', 'en': 'Observed provider signal'}}]}
        report['redirect_chain'] = {'status': 'complete', 'final_url': 'https://final.example.org/', 'hops': [
            {'url': 'https://example.org/', 'http_status': 302, 'connected_ip': '192.0.2.20'},
            {'url': 'https://final.example.org/', 'http_status': 200, 'connected_ip': '192.0.2.21'}]}
        report['url_analysis']['reputation'] = {'status': 'partial', 'providers': {'virustotal': {'status': 'reported',
            'vendor_counts': {'malicious': 2, 'suspicious': 1, 'harmless': 11, 'undetected': 14, 'timeout': 20}},
            'safe_browsing': {'status': 'pending'}}}
        report['ip_info']['addresses'] = [{'address': '192.0.2.20', 'scope': 'special_use', 'reverse_dns': {'status': 'not_requested'},
                                           'reputation': {'status': 'inconclusive', 'network': {'country': 'JO', 'asn': None, 'as_owner': None}}}]
        with patch('flask_web.httpx.Client') as engine:
            self.result = report
            engine.return_value.__enter__.return_value.post.return_value = self.engine_reply()
            response = self.client.post('/scan/link', data={'csrf': self.csrf, 'target': 'https://example.org/'})
        self.assertEqual(200, response.status_code)
        self.assertIn(b'data-tone="potential_threat"', response.data)
        self.assertIn(b'data-final="true"', response.data)
        self.assertIn(b'3/28', response.data)
        self.assertNotIn(b'0/90', response.data)
        self.assertEqual(1, response.data.count('🇯🇴'.encode()))
        self.assertIn(b'192.0.2.21', response.data)
        self.assertIn(b'class="link-technical"', response.data)

    def test_pending_or_malformed_vendor_data_has_no_count(self):
        counts = {'malicious': 0, 'suspicious': 0, 'harmless': 50, 'undetected': 40}
        self.assertIsNone(provider_ratio({'status': 'pending', 'vendor_counts': counts}))
        self.assertIsNone(provider_ratio({'status': 'reported', 'vendor_counts': {**counts, 'malicious': False}}))
        self.assertIsNone(provider_ratio({'status': 'reported'}))
        self.assertEqual({'flagged': 0, 'total': 90}, provider_ratio({'status': 'reported', 'vendor_counts': counts}))
