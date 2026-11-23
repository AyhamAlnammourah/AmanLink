"""Generated harmless QR images only. No actions, real destinations or external APIs."""
import io
import json
import subprocess
import unittest
from unittest.mock import patch, AsyncMock
import cv2
import numpy as np
from PIL import Image
from fastapi import UploadFile, HTTPException
from core.qr_decode import decode_image, decode_pixels
from core.qr_scanner import scan_qr, check_qr_reputation
from core.models import Indicator, ThreatLevel
from core.qr_payload import analyze_qr_payload
from core.message_analyzer import analyze_message


def qr_image(text):
    matrix = cv2.QRCodeEncoder_create().encode(text)
    matrix = cv2.copyMakeBorder(matrix, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255)
    matrix = cv2.resize(matrix, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    return Image.fromarray(matrix)


def png(image):
    output = io.BytesIO()
    image.save(output, format='PNG')
    return output.getvalue()


class HardenedQRTest(unittest.TestCase):
    def test_rotated_low_contrast_generated_codes_decode_actual_payload(self):
        base = qr_image('https://example.org/review?item=123')
        cases = [base.rotate(90, expand=True), base.rotate(23, expand=True, fillcolor=255)]
        contrast = np.array(base)
        cases.append(Image.fromarray(np.where(contrast < 128, 110, 150).astype('uint8')))
        for image in cases:
            with self.subTest(size=image.size):
                decoded = decode_pixels(png(image))
                self.assertIn('https://example.org/review?item=123', [p['text'] for p in decoded['payloads']])
                self.assertTrue(decoded['metadata_stripped'])

    def test_multiple_unique_codes_are_all_analyzed_and_shorteners_flagged(self):
        first, second = qr_image('https://example.com/full/path'), qr_image('https://bit.ly/synthetic-test')
        canvas = Image.new('L', (first.width+second.width+96, max(first.height, second.height)+64), 255)
        canvas.paste(first, (16, 16)); canvas.paste(second, (first.width+64, 16))
        result = scan_qr(png(canvas))
        self.assertEqual(2, result['details']['unique_payload_count'])
        codes = result['details']['codes']
        self.assertEqual({'https://example.com/full/path', 'https://bit.ly/synthetic-test'}, {c['details']['full_url'] for c in codes})
        self.assertTrue(any(item['signal'] == 'shortener' for item in result['evidence']))
        self.assertTrue(all(not code['details']['actions_performed'] for code in codes))

    def test_opencv_fallback_when_zbar_is_unavailable(self):
        original_import = __import__
        def imported(name, *args, **kwargs):
            if name.startswith('pyzbar'): raise ImportError('test decoder availability')
            return original_import(name, *args, **kwargs)
        with patch('builtins.__import__', side_effect=imported):
            result = decode_pixels(png(qr_image('https://example.com')))
        self.assertEqual('unavailable', result['decoders']['pyzbar'])
        self.assertIn('https://example.com', [p['text'] for p in result['payloads']])

    def test_native_worker_timeout_is_explicit_and_does_not_fake_a_verdict(self):
        data = png(qr_image('https://example.com'))
        result = decode_image(data, timeout=0.001)
        self.assertEqual('decode_timeout', result['reason'])
        self.assertEqual([], result['payloads'])

    def test_exif_is_not_forwarded_to_decoders_or_response(self):
        image = qr_image('https://example.com/metadata').convert('RGB')
        exif = Image.Exif(); exif[274] = 6; exif[315] = 'PRIVATE_METADATA_FIXTURE'
        buffer = io.BytesIO(); image.save(buffer, format='JPEG', quality=95, exif=exif)
        result = scan_qr(buffer.getvalue())
        self.assertEqual('URL', result['details']['qr_type'])
        self.assertTrue(result['details']['metadata_stripped'])
        self.assertNotIn('PRIVATE_METADATA_FIXTURE', json.dumps(result))

    def test_invalid_oversized_and_non_qr_images_inconclusive(self):
        for data in (b'not an image', b'x'*(5*1024*1024+1), png(Image.new('RGB', (120,120), 'white'))):
            result = scan_qr(data)
            self.assertEqual('inconclusive', result['details']['analysis_status'])
            self.assertEqual('use_caution', result['threat_level'])

    def test_uri_categories_secrets_and_complete_url_preview(self):
        cases = {'WIFI:T:WPA;S:Test;P:SYNTHETIC_PRIVATE;;': 'WIFI',
            'BEGIN:VCARD\nVERSION:3.0\nFN:Test Contact\nTEL:+12025550123\nEND:VCARD': 'VCARD',
            'sms:+12025550123?body=SYNTHETIC_PRIVATE': 'SMS', 'SMSTO:+12025550123:SYNTHETIC_PRIVATE': 'SMS',
            'tel:+12025550123': 'TEL', 'bitcoin:synthetic-test-target?amount=1': 'PAYMENT',
            'upi://pay?pa=fixture&token=SYNTHETIC_PRIVATE': 'PAYMENT',
            'otpauth://totp/Test?secret=SYNTHETIC_PRIVATE': 'AUTHENTICATOR'}
        for value, expected in cases.items():
            with self.subTest(type=expected):
                result = analyze_qr_payload(value)
                self.assertEqual(expected, result['details']['qr_type'])
                self.assertNotIn('SYNTHETIC_PRIVATE', json.dumps(result))
                for finding in result['evidence']:
                    self.assertTrue(finding['explanation']['ar']); self.assertTrue(finding['explanation']['en'])
        url = 'https://example.com/path?long=' + 'x'*400 + '&item=123#section'
        self.assertEqual(url, analyze_qr_payload(url)['details']['full_url'])
        hidden = analyze_qr_payload('https://user:SYNTHETIC_PRIVATE@example.com/path')
        self.assertIsNone(hidden['details']['full_url'])
        self.assertNotIn('SYNTHETIC_PRIVATE', json.dumps(hidden))
        self.assertFalse(hidden['details']['reputation_allowed'])

    def test_malformed_sms_authority_is_inconclusive_not_an_exception(self):
        result = analyze_qr_payload('sms://[invalid?body=PRIVATE_BODY')
        self.assertEqual('SMS', result['details']['qr_type'])
        self.assertEqual('inconclusive', result['details']['analysis_status'])
        self.assertNotIn('PRIVATE_BODY', json.dumps(result))
        payment = analyze_qr_payload('upi://[invalid?token=PRIVATE_TOKEN')
        self.assertEqual('PAYMENT', payment['details']['qr_type'])
        self.assertNotIn('PRIVATE_TOKEN', json.dumps(payment))

    def test_shared_cross_modal_limits_do_not_claim_a_complete_match(self):
        result = analyze_message('See https://example.com', qr_urls=['https://example.com/path'], qr_coverage_limited=True)
        self.assertEqual('limited_coverage', result['details']['qr_comparison']['status'])
        self.assertEqual('use_caution', result['threat_level'])


class QRUploadCleanupTest(unittest.IsolatedAsyncioTestCase):
    async def test_reputation_preserves_pending_without_marking_provider_complete(self):
        from external.url_reputation import unavailable

        with patch("core.qr_scanner.decode_image", return_value={"status": "ok",
                   "payloads": [{"text": "https://example.org"}]}):
            result = scan_qr(b"decoder fixture")
        provider = AsyncMock(return_value=unavailable("virustotal", attempted=True, status="pending"))
        result = await check_qr_reputation(result, {"virustotal": provider})
        self.assertEqual([], result["details"]["external_apis_used"])
        self.assertEqual([{"code_index": 1, "source": "virustotal", "status": "pending",
                           "attempted": True, "completed": False}], result["details"]["reputation_checks"])
        self.assertEqual("inconclusive", result["details"]["analysis_status"])

    async def test_reputation_timeout_is_bounded_bilingual_and_inconclusive(self):
        import asyncio
        async def slow(url):
            await asyncio.sleep(1)
        result = scan_qr(png(qr_image('https://example.com')))
        result = await check_qr_reputation(result, {'test_provider': slow}, timeout=0.001)
        self.assertEqual('inconclusive', result['details']['analysis_status'])
        self.assertEqual('unavailable', result['details']['reputation_checks'][0]['status'])
        item = result['evidence'][-1]
        self.assertEqual('reputation_unavailable', item['signal'])
        self.assertTrue(item['explanation']['ar']); self.assertTrue(item['explanation']['en'])

    async def test_reputation_checks_at_most_five_urls_and_excludes_credentials(self):
        values = ['https://example.com/' + str(index) for index in range(7)]
        values.insert(0, 'https://user:PRIVATE_SECRET@example.com/')
        with patch('core.qr_scanner.decode_image', return_value={'status': 'ok',
                'payloads': [{'text': value} for value in values]}):
            result = scan_qr(b'test decoder boundary')
        provider = AsyncMock(return_value=[Indicator(label='No matches', detail='Synthetic HTTP fixture only.', severity=ThreatLevel.NO_WARNING)])
        result = await check_qr_reputation(result, {'test_provider': provider})
        self.assertEqual(5, provider.await_count)
        self.assertTrue(result['details']['reputation_coverage_limited'])
        self.assertNotIn('PRIVATE_SECRET', json.dumps(result))

    async def test_upload_closed_on_success_decoder_error_and_size_rejection(self):
        import main
        for mode in ('normal', 'error', 'size'):
            upload = UploadFile(filename='fixture.png', file=io.BytesIO(png(qr_image('https://example.com'))))
            if mode == 'error':
                with patch('main._scan_qr', side_effect=RuntimeError('test-only failure')):
                    with self.assertRaises(RuntimeError): await main.scan_qr_endpoint(upload, False)
            elif mode == 'size':
                with patch.object(upload, 'read', AsyncMock(return_value=b'x'*(5*1024*1024+1))):
                    with self.assertRaises(HTTPException): await main.scan_qr_endpoint(upload, False)
            else:
                with patch('main.check_safe_browsing', AsyncMock()) as provider:
                    await main.scan_qr_endpoint(upload, False)
                    provider.assert_not_awaited()
            self.assertTrue(upload.file.closed)
