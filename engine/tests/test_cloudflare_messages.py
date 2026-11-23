import json
import unittest
from unittest.mock import AsyncMock, patch

import httpx
from pydantic import ValidationError

import main
from config import provider_overrides
from external.cloudflare_messages import check_cloudflare_message


ACCOUNT = 'a' * 32
TOKEN = 'test_token_' + 'b' * 29
SETTING = 'cloudflare_workers_ai_credential'


def completion(evidence, reason='stop'):
    return {'choices': [{'message': {'content': json.dumps({'evidence': evidence})}, 'finish_reason': reason}]}


class CloudflareMessageTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.addCleanup(provider_overrides.reset, provider_overrides.set({SETTING: f'{ACCOUNT}:{TOKEN}'}))

    async def test_own_consent_and_text_are_required(self):
        with patch('external.cloudflare_messages.httpx.AsyncClient') as client:
            self.assertEqual('not_requested', (await check_cloudflare_message('Sample message'))['status'])
            self.assertEqual('no_text', (await check_cloudflare_message(' ', True))['status'])
            with patch('main.check_gemini_sms', AsyncMock(return_value=[])):
                result = await main.scan_message_endpoint(main.MessageRequest(text='Sample', user_consent=True))
            self.assertNotIn('cloudflare_workers_ai', result['details'])
            client.assert_not_called()
        with self.assertRaises(ValidationError):
            main.MessageRequest(text='Sample', cloudflare_consent='yes')

    async def test_outbound_request_is_bounded_and_verdict_remains_local(self):
        quote = 'ابعث الرمز الآن'
        text = quote + ' ' + ('س' * 2000) + 'not-sent'
        local = await main.scan_message_endpoint(main.MessageRequest(text=text))

        def handler(request):
            self.assertEqual(f'https://api.cloudflare.com/client/v4/accounts/{ACCOUNT}/ai/v1/chat/completions', str(request.url))
            self.assertEqual(f'Bearer {TOKEN}', request.headers['Authorization'])
            payload = json.loads(request.content)
            self.assertEqual('@cf/google/gemma-4-26b-a4b-it', payload['model'])
            self.assertIs(payload['store'], False)
            self.assertEqual(text[:2000], json.loads(payload['messages'][1]['content']))
            self.assertNotIn('example.invalid', request.content.decode())
            return httpx.Response(200, json=completion([{'signal': 'sensitive_request', 'quote': quote}]))

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        with patch('external.cloudflare_messages.httpx.AsyncClient', return_value=client), patch('main.check_gemini_sms') as gemini:
            result = await main.scan_message_endpoint(main.MessageRequest(
                text=text, cloudflare_consent=True, qr_urls=['https://example.invalid/placeholder']))
        gemini.assert_not_called()
        opinion = result['details']['cloudflare_workers_ai']
        self.assertEqual('ok', opinion['status'])
        self.assertEqual(quote, opinion['evidence'][0]['quote'])
        self.assertEqual({'en', 'ar'}, set(opinion['evidence'][0]['explanation']))
        self.assertEqual('Cloudflare Workers AI (Gemma 4)', opinion['evidence'][0]['source'])
        self.assertEqual(['cloudflare_workers_ai'], result['details']['external_apis_used'])
        self.assertEqual(local['threat_level'], result['threat_level'])

    async def test_missing_credentials_and_http_errors_are_unavailable(self):
        with patch('external.cloudflare_messages.httpx.AsyncClient') as client:
            context = provider_overrides.set({SETTING: ''})
            try:
                self.assertEqual({'status': 'unavailable', 'attempted': False, 'evidence': []},
                                 await check_cloudflare_message('sample', True))
            finally:
                provider_overrides.reset(context)
            client.assert_not_called()

        for code in (302, 403, 429, 503):
            with self.subTest(code=code):
                client = httpx.AsyncClient(transport=httpx.MockTransport(lambda _: httpx.Response(code)))
                with patch('external.cloudflare_messages.httpx.AsyncClient', return_value=client):
                    self.assertEqual({'status': 'unavailable', 'attempted': True, 'evidence': []},
                                     await check_cloudflare_message('sample', True))

    async def test_untrusted_excerpts_and_incomplete_responses_are_inconclusive(self):
        for body in (completion([{'signal': 'pressure', 'quote': 'Invented'}]),
                     completion([{'signal': 'made_up', 'quote': 'sample'}]),
                     completion([], 'length'), {'choices': []}):
            with self.subTest(body=body):
                client = httpx.AsyncClient(transport=httpx.MockTransport(lambda _: httpx.Response(200, json=body)))
                with patch('external.cloudflare_messages.httpx.AsyncClient', return_value=client):
                    self.assertEqual({'status': 'inconclusive', 'attempted': True, 'evidence': []},
                                     await check_cloudflare_message('sample', True))
