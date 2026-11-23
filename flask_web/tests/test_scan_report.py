import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

from flask_web import create_app


class ScanReportTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.client = create_app({'TESTING': True, 'SECRET_KEY': 'report-test', 'ENGINE_API_SECRET': 'fixture',
                                  'ACCOUNT_DATABASE': Path(directory.name) / 'account.sqlite'}).test_client()
        self.client.get('/tools')
        with self.client.session_transaction() as session:
            session['locale'] = 'en'
            self.csrf = session['csrf']

    def submit(self, tool, report, **fields):
        result = httpx.Response(200, request=httpx.Request('POST', 'http://127.0.0.1:8000/'), json=report)
        with patch('flask_web.httpx.Client') as engine:
            engine.return_value.__enter__.return_value.post.return_value = result
            page = self.client.post('/tools/' + tool, data={'csrf': self.csrf, **fields})
        self.assertEqual(200, page.status_code)
        self.assertIn(b'class="link-verdict"', page.data)
        return page.data

    @staticmethod
    def report(kind, details, verdict='no_warning'):
        return {'scan_type': kind, 'threat_level': verdict, 'details': details, 'analysis': {'schema_version': 1},
                'evidence': [{'signal': 'fixture', 'source': 'Local inspection',
                              'explanation': {'en': 'An observed finding', 'ar': 'مؤشر مرصود'}}]}

    def test_file_orders_warning_evidence_first_and_shows_real_coverage(self):
        data = self.report('file', {'file_size_bytes': 123, 'detected_mime': 'application/zip', 'file_extension': '.zip',
                                    'archive': {'status': 'ok', 'entries': 3}, 'reputation': {'status': 'reported',
                                    'stats': {'malicious': 2, 'suspicious': 1, 'harmless': 11, 'undetected': 14}}},
                           verdict='potential_threat')
        report = self.submit('file', data, file=(io.BytesIO(b'test'), 'fixture.zip'))
        self.assertLess(report.index(b'data-report-section="evidence"'), report.index(b'data-report-section="file"'))
        self.assertIn(b'Archive inspection', report)
        self.assertIn(b'3/28', report)
        self.assertNotIn(b'data-report-section="qr"', report)

    def test_message_shows_scope_before_evidence_and_omits_submitted_content(self):
        data = self.report('message', {'links_found': 2, 'links_analyzed': 1,
                                       'links': [{'host': 'example.org', 'url': 'https://example.org/private-fixture'}],
                                       'gemini': {'status': 'not_requested'}})
        report = self.submit('message', data, value='synthetic-mail-content')
        self.assertLess(report.index(b'data-report-section="message"'), report.index(b'data-report-section="evidence"'))
        self.assertIn(b'example.org', report)
        self.assertIn(b'not requested', report)
        self.assertNotIn(b'private-fixture', report)
        self.assertNotIn(b'synthetic-mail-content', report)

    def test_email_separates_header_claims_from_dns_and_crypto(self):
        data = self.report('email', {'email_metadata': {'header_claims_status': 'present_untrusted',
            'cryptographic_verification_status': 'not_performed', 'authentication_results_count': 1},
            'dns': {'spf': {'status': 'present'}, 'dmarc': {'status': 'unavailable'}},
            'authentication_results_raw': ['private-header-fixture']})
        report = self.submit('email', data, file=(io.BytesIO(b'fixture'), 'fixture.eml'))
        self.assertIn(b'Present, origin unverified', report)
        self.assertIn(b'Not performed', report)
        self.assertIn(b'data-state="unavailable"', report)
        self.assertIn(b'Some checks were inconclusive', report)
        self.assertNotIn(b'private-header-fixture', report)

    def test_qr_non_url_does_not_show_link_provider_cards(self):
        data = self.report('qr', {'codes': [{'details': {'qr_type': 'WIFI', 'reputation_allowed': False,
                            'password': 'private-wifi-fixture'}}], 'user_consent': True})
        report = self.submit('qr', data, file=(io.BytesIO(b'fixture'), 'fixture.png'))
        self.assertIn(b'Decoded QR results', report)
        self.assertIn(b'WIFI', report)
        self.assertNotIn(b'data-report-section="coverage"', report)
        self.assertNotIn(b'private-wifi-fixture', report)

    def test_image_is_an_observation_and_puts_reported_location_group_first(self):
        data = {'format': 'JPEG', 'width': 20, 'height': 15, 'metadata_fields': [
            {'group': 'exif', 'name': 'EXIF fixture', 'status': 'value', 'value': 'EXIF_VALUE'},
            {'group': 'gps', 'name': 'GPS fixture', 'status': 'value', 'value': 'GPS_VALUE'}]}
        report = self.submit('image', data, file=(io.BytesIO(b'fixture'), 'fixture.jpg'))
        self.assertIn(b'data-tone="observation"', report)
        self.assertLess(report.index(b'GPS_VALUE'), report.index(b'EXIF_VALUE'))
        self.assertNotIn(b'data-tone="no_warning"', report)
