"""Endpoint regressions with synthetic data; no external services are contacted."""
import io
import unittest
from unittest.mock import AsyncMock, patch

import cv2
from fastapi import UploadFile

import main
from core.models import Indicator, ThreatLevel


def qr_bytes():
    image = cv2.QRCodeEncoder_create().encode("https://example.com")
    image = cv2.copyMakeBorder(image, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255)
    image = cv2.resize(image, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    return cv2.imencode('.png', image)[1].tobytes()


class ScanEndpointsTest(unittest.IsolatedAsyncioTestCase):
    def indicators(self):
        return [Indicator(label='Synthetic external finding', detail='Test only.', severity=ThreatLevel.POTENTIAL_THREAT)]

    def assert_result(self, result):
        self.assertEqual(result['threat_level'], 'potential_threat')
        self.assertTrue(all(isinstance(item, dict) for item in result['indicators']))
        self.assertTrue(any(item['label'] == 'Synthetic external finding' for item in result['indicators']))

    async def test_link_merges_external_indicator_models(self):
        with patch('main.check_safe_browsing', AsyncMock(return_value=self.indicators())), patch('main.check_virustotal_url', AsyncMock(return_value=[])):
            self.assert_result(await main.scan_link_endpoint(main.LinkRequest(url='https://example.com', user_consent=True)))

    async def test_file_merges_external_indicator_models(self):
        lookup = {'status': 'reported', 'attempted': True, 'stats': {'malicious': 1, 'suspicious': 0, 'harmless': 0, 'undetected': 1}}
        with patch('main.check_virustotal_file_hash', AsyncMock(return_value=lookup)) as provider:
            result = await main.scan_file_endpoint(UploadFile(filename='sample.txt', file=io.BytesIO(b'test only')), True)
            self.assertEqual('potential_threat', result['threat_level'])
            self.assertTrue(any(item['signal'] == 'vt_report' for item in result['indicators']))
            self.assertEqual(64, len(provider.call_args.args[0]))

    async def test_sms_merges_external_indicator_models(self):
        with patch('main.check_gemini_sms', AsyncMock(return_value=self.indicators())):
            self.assert_result(await main.scan_sms_endpoint(main.SMSRequest(message='Synthetic message.', user_consent=True)))

    async def test_qr_merges_external_indicator_models_and_reports_external_use(self):
        with patch('external.apis.check_safe_browsing', AsyncMock(return_value=self.indicators())), patch('external.apis.check_virustotal_url', AsyncMock(return_value=[])):
            result = await main.scan_qr_endpoint(UploadFile(filename='sample.png', file=io.BytesIO(qr_bytes())), True)
            self.assert_result(result)
            self.assertEqual(result['details']['external_apis_used'], ['safe_browsing', 'virustotal'])

    async def test_local_checks_never_call_external_apis(self):
        with patch('main.check_safe_browsing', AsyncMock()) as safe, patch('main.check_virustotal_url', AsyncMock()) as url, patch('main.check_virustotal_file_hash', AsyncMock()) as file_hash, patch('main.check_gemini_sms', AsyncMock()) as gemini, patch('main.check_hibp', AsyncMock()) as hibp:
            await main.scan_link_endpoint(main.LinkRequest(url='https://example.com'))
            await main.scan_file_endpoint(UploadFile(filename='sample.txt', file=io.BytesIO(b'test only')), False)
            await main.scan_sms_endpoint(main.SMSRequest(message='Synthetic message.'))
            await main.scan_breach_endpoint(main.BreachRequest(email='tester@example.com'))
            for api in (safe, url, file_hash, gemini, hibp):
                api.assert_not_awaited()

    async def test_qr_without_consent_stays_local(self):
        with patch('external.apis.check_safe_browsing', AsyncMock()) as safe, patch('external.apis.check_virustotal_url', AsyncMock()) as url:
            result = await main.scan_qr_endpoint(UploadFile(filename='sample.png', file=io.BytesIO(qr_bytes())), False)
            self.assertEqual(result['details']['extracted_data'], 'https://example.com')
            self.assertEqual(result['details']['external_apis_used'], [])
            safe.assert_not_awaited()
            url.assert_not_awaited()

    async def test_external_services_receive_normalized_url(self):
        with patch('main.check_safe_browsing', AsyncMock(return_value=[])) as safe, patch('main.check_virustotal_url', AsyncMock(return_value=[])) as url:
            result = await main.scan_link_endpoint(main.LinkRequest(url='example.com/path', user_consent=True))
            safe.assert_awaited_once_with('https://example.com/path')
            url.assert_awaited_once_with('https://example.com/path')
            self.assertTrue(result['details']['scheme_inferred'])

    async def test_invalid_website_input_is_not_sent_to_external_services(self):
        with patch('main.check_safe_browsing', AsyncMock()) as safe, patch('main.check_virustotal_url', AsyncMock()) as url:
            result = await main.scan_link_endpoint(main.LinkRequest(url='https://', user_consent=True))
            self.assertFalse(result['details']['input_valid'])
            safe.assert_not_awaited()
            url.assert_not_awaited()

    async def test_local_endpoint_preserves_the_connection_only_explanation(self):
        result = await main.scan_link_endpoint(main.LinkRequest(url='http://google.com'))
        self.assertIn('no other local warning signs', result['summary'])


if __name__ == '__main__':
    unittest.main()
