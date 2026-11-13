import io
import json
import struct
import unittest
import zipfile
from PIL import Image, PngImagePlugin
import httpx
import main
from core.file_scanner import scan_file
from core.file_signatures import inspect_signature
from core.image_privacy import inspect_image, scrub_image
from core.qr_payload import analyze_qr_payload
from core.qr_scanner import scan_qr
from file_fixtures import pdf_bytes


class MasterFeaturesTest(unittest.TestCase):
    def test_executable_content_disguised_as_png_is_detected(self):
        data = bytearray(1024)
        data[:2] = b'MZ'
        struct.pack_into('<I', data, 60, 128)
        data[128:132] = b'PE\0\0'
        result = scan_file(bytes(data), 'invoice.png')
        self.assertEqual(result['details']['detected_kind'], 'Windows executable')
        self.assertEqual(result['threat_level'], 'potential_threat')

    def test_multiple_dots_and_small_size_do_not_mean_malware(self):
        result = scan_file(pdf_bytes(), 'report.v2.pdf')
        self.assertEqual(result['threat_level'], 'no_warning')
        mismatch = scan_file(pdf_bytes(), 'report.png')
        self.assertEqual(mismatch['threat_level'], 'use_caution')
        self.assertEqual(scan_file(b'MZnot-a-PE', 'test.bin')['details']['detected_kind'], 'Unknown / no supported signature')

    def test_office_container_signature_does_not_extract_members(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as archive:
            archive.writestr('[Content_Types].xml', '<Types/>')
            archive.writestr('xl/workbook.xml', '<workbook/>')
        signature = inspect_signature(buffer.getvalue())
        self.assertIn('.xlsx', signature['extensions'])
        self.assertIn('.xlsm', signature['extensions'])

    def test_image_metadata_is_removed_and_orientation_preserved(self):
        image = Image.new('RGB', (8, 4), 'red')
        exif = Image.Exif(); exif[271] = 'Synthetic camera'; exif[306] = '2026:11:08 10:00:00'; exif[274] = 6
        source = io.BytesIO(); image.save(source, format='JPEG', exif=exif)
        inspection = inspect_image(source.getvalue())
        self.assertTrue(inspection['exif_present'])
        clean = scrub_image(source.getvalue())
        with Image.open(io.BytesIO(clean)) as output:
            self.assertEqual(output.size, (4, 8))
            self.assertFalse(output.getexif())
            self.assertFalse(output.info)
        self.assertNotIn(b'Synthetic camera', clean)

    def test_png_text_comments_are_removed(self):
        info = PngImagePlugin.PngInfo(); info.add_text('Comment', 'private hidden note')
        source = io.BytesIO(); Image.new('RGB', (4, 4)).save(source, format='PNG', pnginfo=info)
        self.assertIn('Comment', inspect_image(source.getvalue())['other_metadata_keys'])
        with Image.open(io.BytesIO(scrub_image(source.getvalue()))) as clean: self.assertFalse(clean.info)

    def test_invalid_images_are_incomplete_checks_not_malicious(self):
        with self.assertRaises(ValueError): inspect_image(b'not a picture')
        self.assertEqual(scan_qr(b'not a picture')['threat_level'], 'use_caution')

    def test_wifi_password_is_never_returned(self):
        for security in ('WPA', 'WPA2', 'WPA3', 'SAE'):
            result = analyze_qr_payload(f'WIFI:T:{security};S:Cafe\\;One;P:VERY_PRIVATE_PASSWORD;;')
            self.assertEqual(result['details']['ssid'], 'Cafe;One')
            self.assertTrue(result['details']['password_present'])
            self.assertEqual(result['threat_level'], 'no_warning')
            self.assertNotIn('VERY_PRIVATE_PASSWORD', json.dumps(result))

    def test_open_wep_and_missing_wifi_passwords_raise_caution(self):
        for data in ('WIFI:T:nopass;S:Cafe;;', 'WIFI:T:WEP;S:Cafe;P:12345;;', 'WIFI:T:WPA;S:Cafe;;'):
            self.assertEqual(analyze_qr_payload(data)['threat_level'], 'use_caution')

    def test_authenticator_setup_secret_is_masked(self):
        result = analyze_qr_payload('otpauth://totp/Demo?secret=VERY_PRIVATE_SECRET')
        self.assertNotIn('VERY_PRIVATE_SECRET', json.dumps(result))


class MasterEndpointsTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        import main
        from unittest.mock import patch
        fixture=patch.object(main.settings,'engine_api_secret','synthetic-isolated-engine-fixture')
        fixture.start();self.addCleanup(fixture.stop)
    async def test_image_inspection_scrub_and_phone_endpoints(self):
        data = io.BytesIO(); Image.new('RGB', (5, 5)).save(data, 'PNG')
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url='http://engine.test') as client:
            headers = {'X-Engine-Secret': main.settings.engine_api_secret}
            for path in ('image-inspect', 'image-scrub'):
                response = await client.post('/extract/'+path, files={'image': ('test.png', data.getvalue(), 'image/png')}, headers=headers)
                self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers['content-type'], 'image/png')
            response = await client.post('/scan/qr-payload', json={'payload': 'WIFI:T:nopass;S:Demo;;'}, headers=headers)
            self.assertEqual(response.json()['details']['qr_type'], 'WIFI')
            response = await client.post('/scan/phone', json={'phone': '+1 (202) 555-0199'}, headers=headers)
            self.assertFalse(response.json()['demo_fixture'])
            self.assertEqual(response.json()['status'],'unknown')
            response = await client.post('/scan/phone', json={'phone': 'not a phone'}, headers=headers)
            self.assertEqual(response.status_code, 422)
            response = await client.post('/scan/phone', json={'phone': '+12025550123'}, headers=headers)
            self.assertEqual(response.json()['status'], 'unknown')


if __name__ == '__main__': unittest.main()
