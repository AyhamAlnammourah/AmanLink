import json
import unittest
from unittest.mock import AsyncMock, patch

import httpx
import main
from config import provider_overrides
from core.sms_scanner import scan_sms
from external.apis import check_gemini_sms


class SMSExplainabilityTest(unittest.IsolatedAsyncioTestCase):
    def test_registration_result_has_normalized_hostname_for_intelligence(self):
        from pathlib import Path
        from core.registration_lookup import registration_metadata
        from core.domain_scanner import scan_domain
        fixture = json.loads((Path(__file__).parent / 'fixtures' / 'rdap_recorded.json').read_text())
        metadata = registration_metadata(fixture['example']['body'], 'example.com')
        metadata.update(source=fixture['example']['provenance']['url'], lookup_method='rdap')
        with patch('core.domain_scanner._lookup.lookup', return_value=metadata):
            result = scan_domain('https://WWW.Example.com/path')
        self.assertEqual(result['details']['host'], 'www.example.com')
        self.assertEqual(result['details']['registered_domain'], 'example.com')

    def test_arabic_request_has_real_quotes(self):
        result = scan_sms('أرسل رمز التحقق فوراً')
        self.assertEqual(result['threat_level'], 'potential_threat')
        self.assertTrue(result['details']['flagged_keywords'])
        self.assertTrue(all(word in 'أرسل رمز التحقق فوراً' for word in result['details']['flagged_keywords']))

    def test_ordinary_otp_advice_does_not_trigger_family_red_alert(self):
        for text in ['Your OTP is 123456. Do not share your code.', 'لا تشارك رمز التحقق مع أي شخص.']:
            self.assertNotEqual(scan_sms(text)['threat_level'], 'potential_threat')

    async def analyze(self, analysis):
        if isinstance(analysis.get('is_phishing'), bool):
            analysis.setdefault('explanation', {'en': 'Synthetic optional opinion.', 'ar': 'رأي اختياري اصطناعي للاختبار.'})
            analysis.setdefault('techniques', [])
        token = provider_overrides.set({'gemini_api_key': 'synthetic-key'})
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.post.return_value = httpx.Response(200, request=httpx.Request('POST', 'https://example.test'), json={
            'candidates': [{'content': {'parts': [{'text': json.dumps(analysis)}]}}]})
        try:
            with patch('external.gemini_messages.httpx.AsyncClient', return_value=client):
                return await check_gemini_sms('Urgent: Send OTP now', True)
        finally:
            provider_overrides.reset(token)

    async def test_gemini_only_highlights_quotes_that_actually_occur(self):
        indicators = await self.analyze({'is_phishing': True, 'confidence': 'high', 'flagged_keywords': ['OTP', 'invented phrase', 'OTP'], 'techniques': ['secret request']})
        self.assertEqual(indicators[0].flagged_keywords, ['OTP'])

    async def test_malformed_ai_fields_are_not_trusted(self):
        indicators = await self.analyze({'is_phishing': 'false', 'confidence': {'bad': 1}, 'flagged_keywords': 'OTP', 'techniques': [None, 5]})
        self.assertEqual(indicators[0].severity.value, 'use_caution')
        self.assertEqual(indicators[0].flagged_keywords, [])

    async def test_sms_endpoint_merges_ai_quotes_with_local_evidence(self):
        from core.models import Indicator, ThreatLevel
        with patch('main.check_gemini_sms', AsyncMock(return_value=[Indicator(label='AI evidence', detail='Test', severity=ThreatLevel.USE_CAUTION, flagged_keywords=['OTP'])])):
            result = await main.scan_sms_endpoint(main.SMSRequest(message='Send OTP now', user_consent=True))
        self.assertIn('OTP', result['details']['flagged_keywords'])


if __name__ == '__main__':
    unittest.main()
