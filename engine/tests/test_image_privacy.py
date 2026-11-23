import io
import struct
import tempfile
import unittest
import zlib
from unittest.mock import patch

import httpx
from PIL import ExifTags, Image, PngImagePlugin
from PIL.TiffImagePlugin import IFDRational

import main
from core.image_privacy import ImagePrivacyError, MAX_IMAGE_PRIVACY_BYTES, inspect_image, open_image, scrub_image
from core.resource_limits import ResourceUnavailable


def png_chunk(kind, value):
    return struct.pack('>I', len(value)) + kind + value + struct.pack('>I', zlib.crc32(kind + value))


def picture(fmt='PNG', **options):
    with Image.new('RGB', (8, 4), 'blue') as image, io.BytesIO() as buffer:
        image.save(buffer, format=fmt, **options)
        return buffer.getvalue()


def metadata_fixture():
    base, gps, ifd = ExifTags.Base, ExifTags.GPS, ExifTags.IFD
    exif = Image.Exif()
    exif[base.Make] = 'Synthetic camera'
    exif[ifd.Exif] = {
        base.DateTimeOriginal: '2026:11:16 09:45:00', base.OffsetTimeOriginal: '+03:00',
        base.LensSerialNumber: 'DEMO-431', base.UserComment: b'ASCII\0\0\0Fixtures only',
        ifd.Interop: {1: 'R98'},
    }
    exif[ifd.GPSInfo] = {
        gps.GPSLatitude: tuple(map(IFDRational, (31, 30, 0))), gps.GPSLatitudeRef: 'N',
        gps.GPSLongitude: tuple(map(IFDRational, (35, 45, 0))), gps.GPSLongitudeRef: 'W',
        gps.GPSAltitude: IFDRational(12, 5), gps.GPSDateStamp: '2026:11:16',
    }
    return exif


def field_map(inspection):
    return {(row['group'], row['name']): row for row in inspection['metadata_fields']}


class ImagePrivacyMetadataTest(unittest.TestCase):
    def test_cleaning_stops_when_encoded_output_exceeds_its_limit(self):
        with patch('core.image_privacy.MAX_CLEAN_PNG_BYTES', 24), self.assertRaises(ImagePrivacyError) as error:
            scrub_image(picture())
        self.assertEqual(error.exception.detail['code'], 'output_size')

    def test_hundred_megapixel_image_is_read_and_larger_image_is_rejected(self):
        with Image.new('1', (10_000, 10_000)) as image, io.BytesIO() as source:
            image.save(source, format='PNG', exif=metadata_fixture())
            self.assertEqual(inspect_image(source)['width'], 10_000)

        png = picture()
        large_header = struct.pack('>II', 10_001, 10_000) + png[24:29]
        oversized = png[:8] + png_chunk(b'IHDR', large_header) + png[33:]
        with self.assertRaises(ImagePrivacyError):
            inspect_image(oversized)

    def test_shared_decoder_keeps_the_twenty_megapixel_default(self):
        png = picture()
        header = struct.pack('>II', 5_001, 4_000) + png[24:29]
        oversized = png[:8] + png_chunk(b'IHDR', header) + png[33:]
        with self.assertRaisesRegex(ImagePrivacyError, '20 megapixels'):
            open_image(oversized, max_bytes=5 * 1024 * 1024)

    def test_nested_exif_gps_and_missing_fields_across_supported_formats(self):
        for fmt in ('JPEG', 'PNG', 'WEBP'):
            with self.subTest(format=fmt):
                result = inspect_image(picture(fmt, exif=metadata_fixture()))
                fields = field_map(result)
                self.assertTrue(result['exif_present'])
                self.assertEqual(result['metadata_issues'], [])
                self.assertEqual(fields['ifd0', 'Make']['value'], 'Synthetic camera')
                self.assertEqual(fields['exif', 'DateTimeOriginal']['value'], '2026:11:16 09:45:00')
                self.assertEqual(fields['exif', 'OffsetTimeOriginal']['value'], '+03:00')
                self.assertEqual(fields['exif', 'LensSerialNumber']['value'], 'DEMO-431')
                self.assertEqual(fields['exif', 'UserComment']['value'], 'Fixtures only')
                self.assertEqual(fields['interop', 'InteropIndex']['value'], 'R98')
                self.assertEqual(fields['gps', 'Latitude']['value'], '31.50000000')
                self.assertEqual(fields['gps', 'Longitude']['value'], '-35.75000000')
                self.assertEqual(fields['gps', 'GPSAltitude']['value'], '12/5')
                self.assertEqual(fields['gps', 'GPSDateStamp']['value'], '2026:11:16')
                self.assertEqual(fields['gps', 'GPSTimeStamp']['status'], 'empty')
                self.assertEqual(fields['ifd0', 'Model']['status'], 'empty')

    def test_png_text_timestamp_and_fields_beyond_the_old_100_row_limit(self):
        info = PngImagePlugin.PngInfo()
        note = 'تعليق تجريبي ' * 40
        info.add_itxt('Comment', note, lang='ar', tkey='تعليق')
        for i in range(150):
            info.add_text(f'field-{i}', f'value-{i}')
        info.add(b'tIME', struct.pack('>H5B', 2026, 11, 16, 8, 47, 52))
        fields = field_map(inspect_image(picture(pnginfo=info)))
        self.assertEqual(fields['text', 'Comment']['value'], note)
        self.assertEqual(fields['text', 'Comment · iTXt language']['value'], 'ar')
        self.assertEqual(fields['text', 'field-149']['value'], 'value-149')
        self.assertEqual(fields['container', 'tIME']['value'], '2026-11-16 08:47:52 UTC')
        self.assertEqual(fields['gps', 'Latitude']['status'], 'empty')

    def test_jpeg_embedded_xmp_iptc_comment_and_opaque_profile(self):
        xmp = b'<x:xmpmeta xmlns:x="adobe:ns:meta/">Synthetic location</x:xmpmeta>'
        caption = b'Synthetic IPTC caption'
        dataset = b'\x1c\x02\x78' + struct.pack('>H', len(caption)) + caption
        photoshop = b'Photoshop 3.0\0' + b'8BIM\x04\x04\0\0' + struct.pack('>I', len(dataset)) + dataset
        if len(dataset) % 2:
            photoshop += b'\0'
        app13 = b'\xff\xed' + struct.pack('>H', len(photoshop) + 2) + photoshop
        jpeg = picture('JPEG', xmp=xmp, comment=b'JPEG comment', icc_profile=b'synthetic profile')
        jpeg = jpeg[:2] + app13 + jpeg[2:]
        fields = field_map(inspect_image(jpeg))
        self.assertEqual(fields['xmp', 'XMP']['value'], xmp.decode())
        self.assertEqual(fields['iptc', 'Caption (2:120)']['value'], caption.decode())
        self.assertEqual(fields['text', 'Comment']['value'], 'JPEG comment')
        self.assertEqual(fields['container', 'icc_profile']['status'], 'binary')
        with Image.open(io.BytesIO(scrub_image(jpeg))) as cleaned:
            self.assertEmptyMetadata(cleaned)

    def assertEmptyMetadata(self, image):
        image.load()
        self.assertFalse(image.info)
        self.assertFalse(image.getexif())

    def test_incomplete_metadata_is_distinct_from_empty(self):
        with patch('core.image_metadata.MAX_DISPLAY_BYTES', 4096):
            info = PngImagePlugin.PngInfo()
            info.add_text('Long', 'a' * 5000)
            result = inspect_image(picture(exif=b'Exif\0\0broken', pnginfo=info))
        fields = field_map(result)
        self.assertEqual(result['metadata_issues'], ['exif_unreadable', 'response_limit'])
        self.assertEqual(fields['text', 'Long']['status'], 'limited')
        self.assertEqual(fields['exif', 'DateTimeOriginal']['status'], 'unavailable')


class ImagePrivacyUploadTest(unittest.IsolatedAsyncioTestCase):
    async def test_busy_cross_process_gate_is_explicitly_unavailable(self):
        secret = 'synthetic-image-test-bridge'
        with patch.object(main.settings, 'engine_api_secret', secret), patch('core.request_security.MachineGate', side_effect=ResourceUnavailable('busy')):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url='http://engine.test',
                                         headers={'X-Engine-Secret': secret}) as client:
                response = await client.post('/extract/image-inspect', files={'image': ('fixture.png', picture(), 'image/png')})
        self.assertEqual(503, response.status_code)
        self.assertEqual('unavailable', response.json()['detail']['status'])
        self.assertNotIn('threat_level', response.json())

    async def test_exact_limit_crosses_multipart_middleware_for_both_actions(self):
        png = picture(exif=metadata_fixture())
        secret = 'synthetic-image-test-bridge'
        with tempfile.TemporaryFile() as source, patch.object(main.settings, 'engine_api_secret', secret):
            source.write(png[:-12])
            chunk = png_chunk(b'nPAd', bytes(1024 * 1024 - 12))
            count, tail = divmod(MAX_IMAGE_PRIVACY_BYTES - len(png), len(chunk))
            for _ in range(count):
                source.write(chunk)
            source.write(png_chunk(b'nPAd', bytes(tail - 12)))
            source.write(png[-12:])
            self.assertEqual(source.tell(), MAX_IMAGE_PRIVACY_BYTES)
            source.flush()

            prefix = (b'--image-test\r\nContent-Disposition: form-data; name="image"; filename="fixture.png"\r\n'
                      b'Content-Type: image/png\r\n\r\n')
            suffix = b'\r\n--image-test--\r\n'

            async def payload():
                source.seek(0)
                yield prefix
                while chunk := source.read(1024 * 1024):
                    yield chunk
                yield suffix

            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url='http://engine.test',
                                         headers={'X-Engine-Secret': secret}) as client:
                async def upload(path, size):
                    source.truncate(size)
                    return await client.post(path, content=payload(), headers={
                        'Content-Type': 'multipart/form-data; boundary=image-test',
                        'Content-Length': str(len(prefix) + size + len(suffix)),
                    })

                for action in ('inspect', 'scrub'):
                    with self.subTest(action=action):
                        path = f'/extract/image-{action}'
                        accepted = await upload(path, MAX_IMAGE_PRIVACY_BYTES)
                        self.assertEqual(accepted.status_code, 200, accepted.text)
                        self.assertEqual(accepted.headers['Cache-Control'], 'no-store')
                        if action == 'inspect':
                            self.assertEqual(field_map(accepted.json())['gps', 'Latitude']['value'], '31.50000000')
                        else:
                            with Image.open(io.BytesIO(accepted.content)) as cleaned:
                                self.assertFalse(cleaned.getexif())
                        oversized = await upload(path, MAX_IMAGE_PRIVACY_BYTES + 1)
                        self.assertEqual(oversized.status_code, 413)
                        self.assertEqual(oversized.json()['detail']['code'], 'size')
