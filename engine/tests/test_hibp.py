"""Mocked HIBP HTTP only: no paid calls, real identities or credentials."""
import io
import json
import logging
import unittest
from unittest.mock import patch
import httpx
from config import provider_overrides
from core.breach_scanner import scan_breach
from external import hibp


class HIBPTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.requests = []
        self.response = httpx.Response(404)
        self.token = provider_overrides.set({'hibp_api_key': '1' * 32})
        hibp._cooldowns.clear()
        async def respond(request):
            self.requests.append(request)
            if isinstance(self.response, Exception):
                raise self.response
            return self.response
        self.client = httpx.AsyncClient(transport=httpx.MockTransport(respond))
        self.addAsyncCleanup(self.client.aclose)
        self.addCleanup(provider_overrides.reset, self.token)
        self.addCleanup(hibp._cooldowns.clear)

    async def core(self, consent=True, email='fixture+tag@example.com'):
        original = hibp.check_hibp
        async def lookup(value, allowed):
            return await original(value, allowed, self.client)
        with patch('core.breach_scanner.check_hibp', side_effect=lookup):
            return await scan_breach(email, consent)

    def record(self):
        return {'Name': 'SyntheticIncident', 'BreachDate': '2024-01-02',
                'DataClasses': ['Email addresses', 'Passwords'], 'IsVerified': True,
                'IsSpamList': False, 'IsFabricated': False,
                'Description': '<script>not retained</script>'}

    async def test_explicit_consent_and_configuration_before_network(self):
        for consent in (False, 'false', 1):
            result = await self.core(consent)
            self.assertEqual('consent_required', result['details']['lookup_reason'])
            self.assertIsNone(result['details']['breach_count'])
        provider_overrides.set({'hibp_api_key': ''})
        self.assertEqual('not_configured', (await self.core())['details']['lookup_reason'])
        self.assertEqual([], self.requests)

    async def test_headers_encoded_address_full_model_and_no_email_in_response(self):
        self.response = httpx.Response(200, json=[self.record()])
        result = await self.core()
        request = self.requests[0]
        self.assertIn('fixture%2Btag%40example.com', str(request.url))
        self.assertEqual('1' * 32, request.headers['hibp-api-key'])
        self.assertEqual('AmanLink-Engine/1.0', request.headers['user-agent'])
        self.assertEqual('false', request.url.params['truncateResponse'])
        self.assertEqual(5, request.extensions['timeout']['read'])
        self.assertEqual('found', result['lookup_status'])
        self.assertEqual(1, result['details']['breach_count'])
        self.assertEqual('2024-01-02', result['details']['breaches'][0]['date'])
        self.assertEqual(['Email addresses', 'Passwords'], result['details']['breaches'][0]['data_classes'])
        self.assertNotIn('fixture+tag@example.com', json.dumps(result))
        self.assertNotIn('Description', json.dumps(result))
        for finding in result['evidence']:
            self.assertTrue(finding['explanation']['ar'])
            self.assertTrue(finding['explanation']['en'])
            self.assertEqual('https://haveibeenpwned.com/', finding['source'])

    async def test_404_is_only_not_found_not_rate_limit_or_other_error(self):
        result = await self.core()
        self.assertEqual('not_found', result['lookup_status'])
        self.assertEqual(0, result['details']['breach_count'])
        self.assertEqual('no_warning', result['threat_level'])
        for code, reason in ((401, 'unauthorized'), (403, 'forbidden'), (500, 'provider_error'), (503, 'service_unavailable'), (400, 'invalid_email')):
            self.response = httpx.Response(code, text='private server error must not appear')
            result = await self.core()
            self.assertEqual('inconclusive', result['lookup_status'])
            self.assertEqual(reason, result['details']['lookup_reason'])
            self.assertIsNone(result['details']['breach_count'])
            self.assertNotIn('private server error', json.dumps(result))

    async def test_retry_after_cooldown_no_identity_retained_and_expiry(self):
        self.response = httpx.Response(429, headers={'Retry-After': '25'})
        with patch('external.hibp.time.monotonic', return_value=100):
            result = await self.core()
            self.assertEqual(25, result['details']['retry_after_seconds'])
            await self.core(email='other@example.org')
        self.assertEqual(1, len(self.requests))
        self.assertEqual(1, len(hibp._cooldowns))
        self.assertTrue(all(isinstance(key, bytes) for key in hibp._cooldowns))
        self.response = httpx.Response(404)
        with patch('external.hibp.time.monotonic', return_value=126):
            self.assertEqual('not_found', (await self.core())['lookup_status'])
        self.assertEqual(2, len(self.requests))

    async def test_missing_or_malformed_data_is_never_a_clean_result(self):
        bad = self.record()
        bad['BreachDate'] = '2024-99-99'
        for response in (httpx.Response(200, json={}), httpx.Response(200, text='invalid-json'),
                         httpx.Response(200, json=[{'Name': 'OnlyName'}]), httpx.Response(200, json=[bad]),
                         httpx.Response(200, content=b'x' * (2 * 1024 * 1024 + 1))):
            self.response = response
            self.assertEqual('invalid_response', (await self.core())['details']['lookup_reason'])
        self.response = httpx.Response(200, json=[])
        self.assertEqual('not_found', (await self.core())['lookup_status'])

    async def test_redirect_not_followed_and_timeout_is_inconclusive(self):
        self.response = httpx.Response(302, headers={'Location': 'https://untrusted.example/key-collector'})
        self.assertEqual('inconclusive', (await self.core())['lookup_status'])
        self.assertEqual(1, len(self.requests))
        self.response = httpx.ReadTimeout('synthetic exception must not be returned')
        result = await self.core()
        self.assertEqual('timeout', result['details']['lookup_reason'])
        self.assertNotIn('synthetic exception', json.dumps(result))
        self.assertFalse(hibp._sensitive.get())

    async def test_http_client_logs_do_not_retain_address_or_key(self):
        output = io.StringIO()
        handler = logging.StreamHandler(output)
        logger = logging.getLogger('httpx')
        previous = logger.level
        logger.setLevel(logging.DEBUG)
        logger.addHandler(handler)
        try:
            await self.core()
        finally:
            logger.removeHandler(handler)
            logger.setLevel(previous)
        self.assertNotIn('fixture', output.getvalue())
        self.assertNotIn('1' * 32, output.getvalue())

    async def test_invalid_input_rejected_without_echo_or_request(self):
        result = await self.core(email='bad input@example.com')
        self.assertEqual('invalid_email', result['details']['lookup_reason'])
        self.assertNotIn('bad input', json.dumps(result))
        self.assertEqual([], self.requests)

    async def test_endpoint_no_store(self):
        import main
        response = await main.scan_breach_endpoint(main.BreachRequest(email='fixture@example.com'))
        self.assertIn('no-store', response.headers['cache-control'])
        self.assertEqual('consent_required', json.loads(response.body)['details']['lookup_reason'])
