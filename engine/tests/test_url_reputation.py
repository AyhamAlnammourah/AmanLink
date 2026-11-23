from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch
import httpx

from external import url_reputation


class UrlReputationTest(unittest.IsolatedAsyncioTestCase):
    def client(self, responses):
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.post.return_value = httpx.Response(200, json=responses[0], request=httpx.Request('POST', 'https://provider.test'))
        if len(responses) > 1:
            client.get.return_value = httpx.Response(200, json=responses[1], request=httpx.Request('GET', 'https://provider.test'))
        return patch('external.url_reputation.httpx.AsyncClient', return_value=client)

    async def test_documented_empty_safe_browsing_object_is_a_completed_check(self):
        with patch.object(url_reputation, 'settings', SimpleNamespace(safe_browsing_api_key='test-only')), self.client([{}]):
            result = await url_reputation.check_safe_browsing('https://example.test')
        self.assertEqual('reported', result.coverage['status'])
        self.assertTrue(result.coverage['completed'])
        self.assertEqual('no_warning', result[0].severity.value)

    async def test_malformed_successes_do_not_become_clean_checks(self):
        for data in ({'unexpected': 'PRIVATE_PROVIDER_DETAIL'}, {'matches': 'invalid'}, {'matches': [{}]}, []):
            with patch.object(url_reputation, 'settings', SimpleNamespace(safe_browsing_api_key='test-only')), self.client([data]):
                result = await url_reputation.check_safe_browsing('https://example.test')
            self.assertFalse(result.coverage['completed'])
            self.assertNotEqual('no_warning', result[0].severity.value)
            self.assertNotIn('PRIVATE_PROVIDER_DETAIL', result[0].detail)

    async def test_virustotal_requires_completed_nonempty_integer_statistics(self):
        cases = [{'status': 'queued'}, {'status': 'completed'}, {'status': 'completed', 'stats': {}},
                 {'status': 'completed', 'stats': {'malicious': 0, 'suspicious': 0, 'harmless': 0, 'undetected': 0}},
                 {'status': 'completed', 'stats': {'malicious': False, 'suspicious': 0, 'harmless': 1, 'undetected': 0}}]
        for attributes in cases:
            with patch.object(url_reputation, 'settings', SimpleNamespace(virustotal_api_key='test-only')), \
                    self.client([{'data': {'id': 'test-analysis'}}, {'data': {'attributes': attributes}}]):
                result = await url_reputation.check_virustotal_url('https://example.test')
            self.assertFalse(result.coverage['completed'])
            self.assertNotEqual('no_warning', result[0].severity.value)
        attributes = {'status': 'completed', 'stats': {'malicious': 0, 'suspicious': 0, 'harmless': 1, 'undetected': 2}}
        with patch.object(url_reputation, 'settings', SimpleNamespace(virustotal_api_key='test-only')), \
                self.client([{'data': {'id': 'test-analysis'}}, {'data': {'attributes': attributes}}]):
            result = await url_reputation.check_virustotal_url('https://example.test')
        self.assertTrue(result.coverage['completed'])
        self.assertEqual('no_warning', result[0].severity.value)
        self.assertEqual(attributes['stats'], result.coverage['vendor_counts'])

    async def test_unconfigured_provider_has_no_attempted_or_completed_check(self):
        with patch.object(url_reputation, 'settings', SimpleNamespace(safe_browsing_api_key='', virustotal_api_key='')), \
                patch('external.url_reputation.httpx.AsyncClient') as transport:
            for check in (url_reputation.check_safe_browsing, url_reputation.check_virustotal_url):
                result = await check('https://example.test')
                self.assertEqual('not_configured', result.coverage['status'])
                self.assertFalse(result.coverage['attempted'])
                self.assertFalse(result.coverage['completed'])
            transport.assert_not_called()

    async def test_link_endpoint_lists_completed_providers_separately_from_consent(self):
        import main
        with patch.object(url_reputation, 'settings', SimpleNamespace(safe_browsing_api_key='', virustotal_api_key='')):
            result = await main.scan_link_endpoint(main.LinkRequest(url='https://example.test', user_consent=True))
        self.assertEqual([], result['details']['external_apis_used'])
        self.assertEqual(['safe_browsing', 'virustotal'], result['details']['providers_requested'])
        self.assertEqual(['not_configured', 'not_configured'], [check['status'] for check in result['details']['reputation_checks']])


if __name__ == '__main__':
    unittest.main()
