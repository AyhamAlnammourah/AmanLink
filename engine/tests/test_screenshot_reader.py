import io
import os
import unittest

from PIL import Image, ImageDraw, ImageFont
from core.screenshot_reader import extract_screenshot
from core.screenshot_reader import screenshot_qr_links


class ScreenshotReaderTest(unittest.TestCase):
    def test_invalid_image_is_rejected(self):
        with self.assertRaises(ValueError): extract_screenshot(b'not an image')

    def test_oversized_file_is_rejected(self):
        with self.assertRaises(ValueError): extract_screenshot(b'x' * (5 * 1024 * 1024 + 1))

    def test_qr_is_decoded_locally_without_opening_the_url(self):
        import cv2
        from unittest.mock import patch
        matrix = cv2.QRCodeEncoder_create().encode('https://destination.example.net/pay')
        matrix = cv2.copyMakeBorder(matrix, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255)
        matrix = cv2.resize(matrix, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
        with patch('requests.sessions.Session.request', side_effect=AssertionError('No network access')):
            result = screenshot_qr_links(Image.fromarray(matrix).convert('RGB'))
        self.assertEqual(result['qr_urls'], ['https://destination.example.net/pay'])
        self.assertEqual(result['qr_codes_detected'], 1)

    @unittest.skipUnless(os.name == 'nt', 'Native Windows OCR integration')
    def test_real_local_ocr_extracts_a_synthetic_message(self):
        image = Image.new('RGB', (1400, 350), 'white')
        draw = ImageDraw.Draw(image)
        font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 46)
        draw.text((30, 45), 'URGENT: Send your verification code now.', font=font, fill='black')
        draw.text((30, 135), 'Visit https://example.com', font=font, fill='black')
        content = io.BytesIO(); image.save(content, format='PNG')
        result = extract_screenshot(content.getvalue())
        self.assertIn('verification code', result['text'].lower())
        self.assertIn('example.com', result['text'].lower())
        self.assertEqual(result['external_services_used'], [])

    @unittest.skipUnless(os.name == 'nt', 'Native Windows Arabic OCR integration')
    def test_arabic_ocr_preserves_logical_word_order(self):
        from pathlib import Path
        from core.message_analyzer import analyze_message
        fixture = Path(__file__).resolve().parents[2] / 'laravel' / 'tests' / 'Fixtures' / 'message-arabic.png'
        result = extract_screenshot(fixture.read_bytes())
        self.assertIn('ارسل رمز التحقق', result['text'])
        self.assertEqual(analyze_message(result['text'])['threat_level'], 'potential_threat')


if __name__ == '__main__':
    unittest.main()
