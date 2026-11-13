import io
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import cv2
from PIL import Image, ImageDraw, ImageFont
from core.universal_probe import probe_path, text_facts
import httpx
import main


class UniversalProbeTest(unittest.TestCase):
    def probe(self, data, name='renamed.bin'):
        with tempfile.TemporaryDirectory(prefix='synthetic-auto-test-') as folder:
            path=Path(folder)/name;path.write_bytes(data)
            with patch('core.universal_probe.extract_screenshot',return_value={'text':''}) as ocr:
                result=probe_path(path)
            return result,ocr

    def qr(self, screenshot=False, fmt='PNG'):
        pixels=cv2.QRCodeEncoder_create().encode('https://example.test/harmless')
        pixels=cv2.copyMakeBorder(pixels,4,4,4,4,cv2.BORDER_CONSTANT,value=255)
        pixels=cv2.resize(pixels,None,fx=8,fy=8,interpolation=cv2.INTER_NEAREST)
        image=Image.fromarray(pixels).convert('RGB')
        if screenshot:
            canvas=Image.new('RGB',(image.width+700,max(image.height,400)),'white');canvas.paste(image,(0,0));ImageDraw.Draw(canvas).text((image.width+15,30),'URGENT: review your package payment',fill='black');image=canvas
        output=io.BytesIO();image.save(output,format=fmt);image.close();return output.getvalue()

    def test_real_qr_in_renamed_image_and_still_gif_are_decoded_by_content(self):
        for fmt in ['PNG','GIF']:
            with self.subTest(fmt=fmt):
                result,ocr=self.probe(self.qr(fmt=fmt),'unrelated.txt')
                self.assertTrue(result['image']);self.assertIn('https://example.test/harmless',result['payloads']);self.assertEqual('ok',result['ocr_status']);self.assertTrue(ocr.call_args.kwargs['scan_codes'] is False)

    def test_screenshot_preserves_qr_and_ocr_as_separate_material(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'screenshot.data';path.write_bytes(self.qr(screenshot=True))
            with patch('core.universal_probe.extract_screenshot',return_value={'text':'Urgent: pay the parcel fee https://example.test/pay'}):
                result=probe_path(path)
            self.assertTrue(result['payloads']);self.assertIn('parcel',result['text'])

    def test_missing_ocr_never_discards_successful_qr(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'qr.data';path.write_bytes(self.qr())
            with patch('core.universal_probe.extract_screenshot',side_effect=RuntimeError('PRIVATE_OCR_ERROR')):
                result=probe_path(path)
            self.assertTrue(result['payloads']);self.assertEqual('unavailable',result['ocr_status']);self.assertTrue(result['coverage_limited']);self.assertNotIn('PRIVATE_OCR_ERROR',str(result))

    def test_valid_image_with_appended_content_is_risky_not_rendered(self):
        result,ocr=self.probe(self.qr()+b'PK\x03\x04SYNTHETIC_TRAILER')
        self.assertTrue(result['structure_mismatch']);self.assertFalse(result['image']);ocr.assert_not_called()

    def test_executable_header_disguised_as_pdf_is_content_identified(self):
        pe=b'MZ'+b'\0'*58+struct.pack('<I',64)+b'PE\0\0'+b'\0'*64
        result,ocr=self.probe(pe,'invoice.pdf');self.assertTrue(result['executable']);self.assertEqual('application/vnd.microsoft.portable-executable',result['mime']);ocr.assert_not_called()
        offset=4096;pe=b'MZ'+b'\0'*58+struct.pack('<I',offset)+b'\0'*(offset-64)+b'PE\0\0'
        result,_=self.probe(pe,'long-header.pdf');self.assertTrue(result['executable'])

    def test_corrupt_image_empty_oversized_and_unknown_binary(self):
        result,_=self.probe(b'\x89PNG\r\n\x1a\ncorrupt');self.assertTrue(result['structure_mismatch'])
        for data in [b'',b'x'*(16*1024*1024+1)]:
            with self.assertRaises(ValueError):self.probe(data)
        result,_=self.probe(bytes(range(256))*4);self.assertTrue(result['unknown']);self.assertFalse(result['image'])

    def test_excessive_zip_nesting_is_rejected_without_extraction(self):
        data=b'harmless'
        for index in range(6):
            buffer=io.BytesIO()
            with zipfile.ZipFile(buffer,'w',zipfile.ZIP_STORED) as archive:archive.writestr('inner.zip' if index else 'note.txt',data)
            data=buffer.getvalue()
        result,_=self.probe(data,'nested.bin');self.assertTrue(result['reject_archive'])

    def test_email_renamed_text_does_not_become_image_or_execute(self):
        result,_=self.probe(b'From: sender@example.test\r\nReceived: from fixture\r\nSubject: Harmless\r\n\r\nFixture','letter.txt');self.assertFalse(result['image']);self.assertFalse(result['executable'])

    def test_url_public_suffix_and_message_detection_facts_are_offline(self):
        self.assertTrue(text_facts('https://google.com/a')['single_url']);self.assertTrue(text_facts('jordanpost.com.jo')['bare_domain'])
        self.assertFalse(text_facts('Urgent: pay a parcel fee https://example.test/pay')['single_url'])
        self.assertTrue(text_facts('From: sender@example.test\nReceived: from fixture\n\nHarmless')['email_headers'])
        self.assertFalse(text_facts('google.invalidsuffix')['single_url'])

    def test_metadata_is_stripped_before_decoders_and_ocr(self):
        image=Image.new('RGB',(30,30),'white');output=io.BytesIO();image.save(output,format='PNG',pnginfo=None);image.close()
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'image.bin';path.write_bytes(output.getvalue())
            def check_pixels(data):
                with Image.open(io.BytesIO(data)) as clean:self.assertFalse(clean.getexif());self.assertFalse(clean.info)
                return {'status':'inconclusive','reason':'no_readable_code','payloads':[]}
            with patch('core.universal_probe.decode_image',side_effect=check_pixels),patch('core.universal_probe.extract_screenshot',return_value={'text':'x'*10000}):
                facts=probe_path(path);self.assertTrue(facts['image']);self.assertTrue(facts['coverage_limited'])

    @unittest.skipUnless(os.name=='nt' and os.environ.get('AMANLINK_LIVE_OCR_TEST')=='1','Opt-in Windows-local OCR integration')
    def test_live_windows_ocr_on_harmless_generated_qr_and_text(self):
        with Image.open(io.BytesIO(self.qr())) as qr:
            canvas=Image.new('RGB',(1300,500),'white');canvas.paste(qr,(20,20));font=ImageFont.truetype(str(Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/'arial.ttf'),36)
            ImageDraw.Draw(canvas).text((qr.width+50,90),'URGENT PACKAGE PAYMENT',font=font,fill='black')
            with tempfile.TemporaryDirectory(prefix='synthetic-live-ocr-') as folder:
                path=Path(folder)/'harmless.png';canvas.save(path);facts=probe_path(path)
            canvas.close()
        if facts['ocr_status']!='ok':self.skipTest('Windows OCR is unavailable on this host; coverage remains explicit')
        self.assertIn('PACKAGE',facts['text'].upper());self.assertTrue(facts['payloads'])


class UniversalEndpointTest(unittest.IsolatedAsyncioTestCase):
    async def test_probe_is_private_metadata_only_and_temporary_upload_is_deleted(self):
        seen=[]
        def inspect(path):
            self.assertTrue(path.exists());self.assertEqual(b'harmless synthetic file',path.read_bytes());seen.append(path)
            return {'image':False,'text':'','payloads':[],'unknown':True}
        with patch.object(main.settings,'engine_api_secret','synthetic-auto-fixture'),patch('core.universal_probe.probe_path',side_effect=inspect):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app,client=('127.0.0.1',1234)),base_url='http://engine.test') as client:
                r=await client.post('/extract/auto-probe',files={'file':('renamed.pdf',b'harmless synthetic file','application/pdf')});self.assertEqual(403,r.status_code);self.assertEqual([],seen)
                r=await client.post('/extract/auto-probe',headers={'X-Engine-Secret':'synthetic-auto-fixture'},files={'file':('renamed.pdf',b'harmless synthetic file','application/pdf')});self.assertEqual(200,r.status_code);self.assertEqual('no-store',r.headers['cache-control']);self.assertNotIn('harmless synthetic file',r.text)
        self.assertTrue(seen);self.assertFalse(seen[0].exists());self.assertFalse(seen[0].parent.exists())

    async def test_text_facts_remain_offline_and_upload_cap_is_applied_before_parsing(self):
        with patch.object(main.settings,'engine_api_secret','synthetic-auto-fixture'),patch('core.public_http.PublicHTTPTransport.handle_request') as outbound:
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app,client=('127.0.0.1',1234)),base_url='http://engine.test') as client:
                headers={'X-Engine-Secret':'synthetic-auto-fixture'}
                r=await client.post('/extract/auto-text',headers=headers,json={'text':'google.com'});self.assertEqual(200,r.status_code);self.assertTrue(r.json()['bare_domain'])
                r=await client.post('/extract/auto-probe',headers={**headers,'Content-Length':str(17*1024*1024+1)},content=b'');self.assertEqual(413,r.status_code)
            outbound.assert_not_called()
