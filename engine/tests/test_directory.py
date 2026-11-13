import unittest
import subprocess
from unittest.mock import patch
from core.directory_matcher import match_domain
from core.directory_health import check_domain, resolve_public, head, run_health_check

ENTITY={'name':'Fixture Bank','aliases':['amanbank'],'official_domains':['amanbank.test'],
        'official_phones':['+96265550123'],'verified_at':'2026-11-13','source':'https://amanbank.test/about'}

class DirectoryTest(unittest.TestCase):
    def test_worker_hard_timeout_is_explicit_without_live_network(self):
        with patch('core.directory_health.subprocess.run',side_effect=subprocess.TimeoutExpired('test-worker',24)):
            self.assertEqual('timeout',run_health_check('fixture.test',['fixture.test'])['reason'])
    def test_exact_none_and_legitimate_unlisted_subdomain(self):
        self.assertEqual('exact',match_domain('amanbank.test',[ENTITY])['match'])
        self.assertEqual('none',match_domain('unrelated.test',[ENTITY])['match'])
        self.assertEqual('none',match_domain('login.amanbank.test',[ENTITY])['match'])
    def test_edit_distance_homoglyph_and_brand_in_subdomain(self):
        for value in ['amanbnk.test','аmanbank.test','amanbank.test.attacker.test']:
            with self.subTest(domain=value): self.assertEqual('lookalike',match_domain(value,[ENTITY])['match'])
    def test_invalid_and_unavailable_are_not_none(self):
        self.assertIsNone(match_domain('https://example.com',[])['match'])
        self.assertEqual('unavailable',match_domain('example.com')['status'])
    def test_health_redirect_allowlist_and_no_query_persistence(self):
        with patch('core.directory_health.resolve_public',return_value=['8.8.8.8']),patch('core.directory_health.head',side_effect=[(301,'/welcome?token=PRIVATE'),(200,None)]) as request:
            result=check_domain('amanbank.test',['amanbank.test'])
            self.assertEqual('ok',result['status']); self.assertNotIn('PRIVATE',str(result)); self.assertEqual(64,len(result['path_sha256']))
        with patch('core.directory_health.resolve_public',return_value=['8.8.8.8']),patch('core.directory_health.head',return_value=(302,'https://127.0.0.1/private')) as request:
            result=check_domain('amanbank.test',['amanbank.test'])
            self.assertEqual('review',result['status']); self.assertEqual(1,request.call_count)
    def test_private_dns_and_timeout_are_review_only(self):
        with patch('core.directory_health.dns.resolver.Resolver') as resolver:
            resolver.return_value.resolve.return_value=['127.0.0.1']
            with self.assertRaisesRegex(ValueError,'blocked_address'): resolve_public('amanbank.test')
        with patch('core.directory_health.resolve_public',side_effect=TimeoutError):
            self.assertEqual('timeout',check_domain('amanbank.test',['amanbank.test'])['reason'])
    def test_tls_keeps_hostname_and_pins_approved_ip(self):
        with patch('core.directory_health.http.client.HTTPSConnection') as https,patch('core.directory_health.socket.create_connection') as connect:
            https.return_value.getresponse.return_value.status=200
            https.return_value.getresponse.return_value.getheader.return_value=None
            head('https://amanbank.test/',['8.8.8.8'])
            self.assertEqual('amanbank.test',https.call_args.args[0])
            self.assertTrue(https.call_args.kwargs['context'].check_hostname)
            https.return_value._create_connection(('amanbank.test',443))
            self.assertEqual(('8.8.8.8',443),connect.call_args.args[0])
            https.return_value.close.assert_called_once()
