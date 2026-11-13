"""Deterministic offline lexical checks; reserved synthetic hosts, never visited."""
import copy
import json
import unittest
from unittest.mock import patch, AsyncMock

from core.link_scanner import scan_link
from core.link_identity import load_rules, entity_context, skeleton


class WeightedLinkTest(unittest.TestCase):
    def ids(self, result):
        return {item['id'] for item in result['signals']}

    def test_benign_official_and_ordinary_urls_do_not_raise_a_warning(self):
        for value in ['google.com', 'www.google.com', 'jordanpost.com.jo', 'https://jordanpost.com.jo/track?item=123456789',
                      'login.example.com', 'https://example.com/account', 'https://example.com/a%20b?q=%D9%85&next=%2Fhome',
                      'https://bücher.de/catalog', 'https://مثال.إختبار/', 'https://www.google.com/login',
                      'https://example.com/about', 'https://example.com:443/a%2Fb?q=name%40example.com']:
            with self.subTest(value=value):
                result = scan_link(value)
                self.assertEqual('no_warning', result['threat_level'])
                self.assertNotIn('encoded_authority', self.ids(result))
                self.assertEqual('not_performed', result['details']['host_checks']['dns'])
                self.assertEqual('not_performed', result['details']['host_checks']['domain_age'])

    def test_counts_and_exact_psl_subdomain_depth(self):
        result = scan_link('https://one.two.three.four.a-b-c-d12345.example.com.jo:8443/login')
        features = result['details']['features']
        self.assertEqual('example.com.jo', result['details']['registered_domain'])
        self.assertEqual(5, features['subdomain_depth'])
        self.assertEqual(3, features['host_hyphen_count'])
        self.assertEqual(5, features['host_digit_count'])
        self.assertEqual(8443, features['port'])
        self.assertTrue({'deep_subdomains', 'many_hyphens', 'many_digits', 'odd_port', 'sensitive_keywords'} <= self.ids(result))

    def test_weight_sum_thresholds_and_bilingual_evidence(self):
        result = scan_link('https://google.attacker.example.org:8443/login')
        self.assertEqual(sum(signal['weight'] for signal in result['signals']), result['details']['lexical_score'])
        self.assertEqual('use_caution', result['threat_level'])
        for item in result['signals']:
            self.assertTrue(item['id'])
            self.assertIsInstance(item['weight'], (int, float))
            self.assertTrue(item['explanation']['ar'])
            self.assertTrue(item['explanation']['en'])
            self.assertTrue(item['source'])
        config = copy.deepcopy(load_rules())
        config['weights']['brand_subdomain'] = 9
        self.assertEqual('potential_threat', scan_link('https://google.attacker.example.org/login', config)['threat_level'])

    def test_userinfo_credentials_never_returned_and_query_at_is_not_userinfo(self):
        result = scan_link('https://google.com:synthetic-private-password@evil.example.org/login')
        self.assertIn('userinfo', self.ids(result))
        self.assertEqual('potential_threat', result['threat_level'])
        self.assertEqual('evil.example.org', result['details']['host'])
        self.assertNotIn('synthetic-private-password', json.dumps(result))
        self.assertNotIn('userinfo', self.ids(scan_link('https://example.com/search?q=a%40b.com')))

    def test_punycode_homoglyph_matches_reference_not_idn_alone(self):
        # Cyrillic er/a mixed into a Latin brand, explicitly synthetic resemblance.
        value = 'https://раypal.com/login'
        result = scan_link(value)
        self.assertIn('idn_homoglyph', self.ids(result))
        self.assertIn('mixed_script', self.ids(result))
        self.assertEqual('potential_threat', result['threat_level'])
        encoded = 'раypal.com'.encode('idna').decode()
        self.assertIn('idn_homoglyph', self.ids(scan_link('https://' + encoded)))
        benign = scan_link('https://bücher.de')
        self.assertIn('idn', self.ids(benign))
        self.assertNotIn('idn_homoglyph', self.ids(benign))
        self.assertEqual(0, benign['details']['lexical_score'])
        self.assertEqual(skeleton('раypal.com'), skeleton('paypal.com'))

    def test_typo_and_brand_tokens_no_substring_false_match(self):
        self.assertIn('typosquatting', self.ids(scan_link('https://gooogle.com')))
        self.assertIn('brand_path', self.ids(scan_link('https://example.org/google/login')))
        self.assertIn('brand_subdomain', self.ids(scan_link('https://google.example.org')))
        self.assertNotIn('brand_subdomain', self.ids(scan_link('https://notgoogle.example.org')))
        self.assertNotIn('brand_path', self.ids(scan_link('https://example.org/googleish')))
        self.assertNotIn('brand_subdomain', self.ids(scan_link('https://accounts.google.com')))

    def test_tld_watchlist_and_shortener_configurable(self):
        config = copy.deepcopy(load_rules())
        config['suspicious_tlds'] = ['org']
        config['shorteners'] = ['short.example.org']
        self.assertIn('shortener', self.ids(scan_link('https://short.example.org', config)))
        self.assertIn('suspicious_tld', self.ids(scan_link('https://example.org', config)))
        self.assertNotIn('suspicious_tld', self.ids(scan_link('https://example.xyz', config)))
        self.assertIn('long_url', self.ids(scan_link('https://example.org/' + 'x' * 220)))

    def test_executable_schemes_never_executed_or_inferred_as_hosts(self):
        for value in ['javascript:alert(1)', 'JaVaScRiPt:void(0)', 'data:text/html,<script>test</script>']:
            result = scan_link(value)
            self.assertEqual('potential_threat', result['threat_level'])
            self.assertIn('dangerous_scheme', self.ids(result))
            self.assertFalse(result['details']['input_valid'])
            self.assertNotIn('<script>', json.dumps(result))

    def test_config_unavailable_is_explicit_not_safe_fallback(self):
        config = copy.deepcopy(load_rules())
        config['thresholds']['use_caution'] = -1
        result = scan_link('google.com', config)
        self.assertEqual('inconclusive', result['details']['analysis_status'])
        self.assertNotEqual('no_warning', result['threat_level'])

    def test_network_calls_are_forbidden_during_all_lexical_checks(self):
        with patch('socket.getaddrinfo', side_effect=AssertionError('No DNS')), \
             patch('httpx.Client.send', side_effect=AssertionError('No HTTP')), \
             patch('requests.sessions.Session.request', side_effect=AssertionError('No PSL fetch')):
            for value in ('google.com', 'jordanpost.com.jo', 'https://раypal.com', 'data:text/html,test', 'http://192.0.2.1:8443/verify'):
                self.assertTrue(scan_link(value)['signals'])

    def test_request_scoped_future_registry_shared_and_reset(self):
        entity = {'name': 'Example Institution', 'official_domains': ['institution.example.org'],
                  'aliases': ['institution'], 'verified_at': '2026-11-12'}
        token = entity_context.set({'status': 'available', 'entities': [entity]})
        try:
            result = scan_link('https://institution.example.net')
            self.assertIn('brand_subdomain', self.ids(result))
            self.assertEqual('available', result['details']['registry_source'])
        finally:
            entity_context.reset(token)
        self.assertNotIn('brand_subdomain', self.ids(scan_link('https://institution.example.net')))


class WeightedEndpointTest(unittest.IsolatedAsyncioTestCase):
    async def test_ids_and_local_score_survive_endpoint_provider_merging(self):
        import main
        from core.models import Indicator, ThreatLevel
        with patch('main.check_safe_browsing', AsyncMock(return_value=[Indicator(label='Synthetic provider signal', detail='Test only', severity=ThreatLevel.POTENTIAL_THREAT)])), \
             patch('main.check_virustotal_url', AsyncMock(return_value=[])):
            result = await main.scan_link_endpoint(main.LinkRequest(url='google.com', user_consent=True))
        self.assertEqual(0, result['details']['lexical_score'])
        self.assertEqual('no_warning', result['details']['lexical_verdict'])
        self.assertEqual('potential_threat', result['threat_level'])
        self.assertEqual('no_matches', result['indicators'][0]['id'])
        self.assertTrue(result['summary_ar'])

    async def test_dangerous_or_credential_urls_never_go_to_providers(self):
        import main
        for url in ['javascript:alert(1)', 'data:text/html,test', 'https://user:synthetic-secret@evil.example.org']:
            with patch('main.check_safe_browsing', AsyncMock()) as sb, patch('main.check_virustotal_url', AsyncMock()) as vt:
                result = await main.scan_link_endpoint(main.LinkRequest(url=url, user_consent=True))
            sb.assert_not_awaited()
            vt.assert_not_awaited()
            self.assertEqual([], result['details']['external_apis_used'])
