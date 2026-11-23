"""False-positive and URL interpretation regressions. No websites are visited."""
import unittest
from unittest.mock import patch

from core.link_scanner import scan_link


class LinkScannerTest(unittest.TestCase):
    def test_ordinary_bare_domains_do_not_invent_an_http_warning(self):
        for address in ['google.com', 'www.google.com', 'example.com', 'google.co.uk', 'www.google.co.uk', 'login.example.com']:
            with self.subTest(address=address):
                result = scan_link(address)
                self.assertEqual(result['threat_level'], 'no_warning')
                self.assertEqual(result['details']['scheme'], 'https')
                self.assertTrue(result['details']['scheme_inferred'])
                self.assertEqual(result['details']['connection_check'], 'Not performed')

    def test_normalization_preserves_user_path_query_and_fragment(self):
        result = scan_link('  example.com/a?next=1#section  ')
        self.assertEqual(result['details']['url'], 'https://example.com/a?next=1#section')
        self.assertEqual(result['details']['original_url'], 'example.com/a?next=1#section')

    def test_protocol_relative_address_assumes_https(self):
        result = scan_link('//example.com/path')
        self.assertEqual(result['details']['url'], 'https://example.com/path')
        self.assertEqual(result['threat_level'], 'no_warning')

    def test_explicit_protocol_is_case_insensitive(self):
        result = scan_link('HTTPS://GOOGLE.COM')
        self.assertEqual(result['threat_level'], 'no_warning')
        self.assertFalse(result['details']['scheme_inferred'])

    def test_ordinary_authentication_and_long_query_are_not_warning_proof_alone(self):
        # Authored lexical cases, never visited; no live service safety is asserted.
        addresses = [
            'https://accounts.google.com/v3/signin/identifier',
            'https://accounts.google.com/v3/signin/identifier?continue=https%3A%2F%2Fmail.google.com%2Fmail%2F&flowName=GlifWebSignIn&service=mail&state=' + 'a' * 250,
            'https://login.microsoftonline.com/common/oauth2/v2.0/authorize?client_id=synthetic-client&response_type=code&redirect_uri=https%3A%2F%2Fexample.test%2Fcallback&scope=openid&state=' + 'b' * 150,
            'https://login.example.com/login',
        ]
        with patch('socket.create_connection', side_effect=AssertionError('No networking')):
            for address in addresses:
                with self.subTest(address=address):
                    result = scan_link(address)
                    self.assertEqual('no_warning', result['threat_level'])
                    self.assertEqual('ok', result['details']['analysis_status'])
                    self.assertEqual('Not performed', result['details']['connection_check'])
                    self.assertTrue(result['evidence'])
                    self.assertIn('do not guarantee safety', result['summary'])

    def test_official_name_does_not_override_actual_foreign_authority(self):
        cases = [
            ('https://accounts.google.com@attacker.example.org/login', 'potential_threat', 'userinfo'),
            ('https://accounts.google.com.attacker.example.org/login', 'use_caution', 'brand_subdomain'),
        ]
        for address, verdict, signal in cases:
            with self.subTest(address=address):
                result = scan_link(address)
                if '@' in address:
                    self.assertEqual('attacker.example.org', result['details']['host'])
                else:
                    self.assertTrue(result['details']['host'].endswith('.attacker.example.org'))
                self.assertEqual('example.org', result['details']['registered_domain'])
                self.assertEqual(verdict, result['threat_level'])
                self.assertIn(signal, [item['signal'] for item in result['evidence']])

    def test_explicit_http_warns_about_connection_without_claiming_phishing(self):
        result = scan_link('http://google.com')
        self.assertEqual(result['threat_level'], 'use_caution')
        self.assertFalse(result['details']['scheme_inferred'])
        self.assertIn('no other local warning signs', result['summary'])
        self.assertIn('does not establish', result['indicators'][0]['detail'])

    def test_https_does_not_hide_deceptive_authority(self):
        result = scan_link('https://google.com@attacker.example.org/login')
        self.assertEqual(result['details']['host'], 'attacker.example.org')
        self.assertEqual(result['threat_level'], 'potential_threat')

    def test_suspicious_bare_domains_still_receive_structural_checks(self):
        result = scan_link('google.attacker.example.org/login')
        self.assertEqual(result['threat_level'], 'use_caution')
        self.assertTrue(any(item['label'] == 'Possible Brand Impersonation' for item in result['indicators']))

    def test_public_suffixes_are_respected(self):
        result = scan_link('www.google.co.uk')
        self.assertEqual(result['details']['registered_domain'], 'google.co.uk')
        self.assertFalse(any(item['label'] == 'Possible Brand Impersonation' for item in result['indicators']))

    def test_normal_percent_encoding_does_not_trigger_obfuscation_warning(self):
        result = scan_link('https://example.com/search?q=hello%20world&text=%D9%85')
        self.assertEqual(result['threat_level'], 'no_warning')

    def test_invalid_input_is_not_described_as_confirmed_malicious(self):
        for address in ['google', 'http://', 'https:///path', 'https://example.com:wrong', 'https://example.com:99999', 'ftp://example.com', 'example .com', 'https://[broken', 'https://example.com\\@evil.test']:
            with self.subTest(address=address):
                result = scan_link(address)
                self.assertEqual(result['threat_level'], 'use_caution')
                self.assertFalse(result['details']['input_valid'])

    def test_local_analysis_does_not_fetch_a_site_or_suffix_list(self):
        with patch('requests.sessions.Session.request', side_effect=AssertionError('Network access is forbidden')) as request:
            self.assertEqual(scan_link('example.com')['threat_level'], 'no_warning')
            request.assert_not_called()


if __name__ == '__main__':
    unittest.main()
