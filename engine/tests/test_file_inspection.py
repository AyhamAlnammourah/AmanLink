"""Static-only synthetic fixtures; no malware, actual bombs or live providers."""
import hashlib
import io
import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch
import httpx
from fastapi import UploadFile, HTTPException
from config import provider_overrides
from core.file_archives import Budget, inspect_zip
from core.file_scanner import scan_file, apply_reputation
from core.file_pdf import inspect_pdf
from external.file_reputation import check_virustotal_file_hash
from file_fixtures import zip_bytes, pdf_bytes, encrypted_flag_zip


class StaticFileTest(unittest.TestCase):
    def ids(self, result):
        return {item['signal'] for item in result['evidence']}

    def test_hash_size_and_risky_extensions_are_observations_not_malware_claims(self):
        data = b'Harmless synthetic content, not a runnable program.'
        for extension in ('.exe', '.scr', '.js', '.vbs', '.lnk', '.iso', '.html'):
            result = scan_file(data, 'sample' + extension)
            self.assertIn('risky_type', self.ids(result))
            self.assertEqual(hashlib.sha256(data).hexdigest(), result['details']['sha256'])
            self.assertEqual(len(data), result['details']['file_size_bytes'])
            self.assertNotIn('confirmed', result['summary'])
            for evidence in result['evidence']:
                self.assertTrue(evidence['explanation']['ar'])
                self.assertTrue(evidence['explanation']['en'])
                self.assertTrue(evidence['source'])

    def test_magic_extension_declared_mime_and_double_extension(self):
        result = scan_file(pdf_bytes(), 'image.png', 'image/png')
        self.assertIn('extension_mismatch', self.ids(result))
        self.assertIn('mime_mismatch', self.ids(result))
        self.assertEqual('application/pdf', result['details']['detected_mime'])
        self.assertIn('double_extension', self.ids(scan_file(b'harmless', 'invoice.pdf.js')))
        self.assertNotIn('double_extension', self.ids(scan_file(pdf_bytes(), 'report.v2.pdf')))

    def test_office_macro_part_present_and_macro_free_container(self):
        entries = {'[Content_Types].xml': b'<Types/>', 'word/document.xml': b'<document/>'}
        normal = scan_file(zip_bytes(entries), 'report.docx')
        self.assertEqual('no_warning', normal['threat_level'])
        entries['word/vbaProject.bin'] = b'Inert named part, not executable VBA.'
        macro = scan_file(zip_bytes(entries), 'report.docm')
        self.assertIn('office_vba', self.ids(macro))
        self.assertEqual(1, macro['details']['archive']['vba_project_parts'])
        self.assertFalse(macro['details']['extension_mismatch'])
        disguised = scan_file(zip_bytes(entries), 'report.docx')
        self.assertTrue(disguised['details']['extension_mismatch'])
        self.assertEqual('application/vnd.ms-word.document.macroEnabled.12', disguised['details']['detected_mime'])

    def test_pdf_escaped_names_compressed_tokens_and_embedded_files(self):
        for compressed in (False, True):
            result = scan_file(pdf_bytes(b'/S /Java#53cript /JS () /Names << /EmbeddedFiles [] >>', compressed), 'sample.pdf')
            self.assertIn('pdf_javascript', self.ids(result))
            self.assertIn('pdf_embedded', self.ids(result))
        benign = scan_file(pdf_bytes(b'/Note (text says /JavaScript /JS /EmbeddedFiles) % /JS\n'), 'sample.pdf')
        self.assertFalse(benign['details']['pdf']['javascript'])
        self.assertFalse(benign['details']['pdf']['embedded_files'])
        self.assertEqual('no_warning', benign['threat_level'])

    def test_pdf_encrypted_corrupt_and_unsupported_filters_inconclusive(self):
        for data in (pdf_bytes(b'/Encrypt 2 0 R'), b'%PDF-1.7\ntruncated',
                     pdf_bytes(b'/Filter /UnsupportedDecode\nstream\nsynthetic\nendstream')):
            self.assertEqual('inconclusive', scan_file(data, 'sample.pdf')['details']['inspection_status'])

    def test_archives_encryption_depth_and_shared_size_budget(self):
        encrypted = scan_file(encrypted_flag_zip(), 'locked.zip')
        self.assertTrue(encrypted['details']['archive']['encrypted'])
        self.assertEqual('inconclusive', encrypted['details']['inspection_status'])
        nested = zip_bytes({'inside.txt': b'harmless'})
        for _ in range(5):
            nested = zip_bytes({'nested.bin': nested})
        result = scan_file(nested, 'nested.zip')
        self.assertIn('nesting_limit', result['details']['archive']['limits_reached'])
        small = inspect_zip(io.BytesIO(zip_bytes({'data.txt': b'x'*64})), Budget(member=32))
        self.assertIn('member_size_limit', small['limits_reached'])
        small = inspect_zip(io.BytesIO(zip_bytes({'a.txt': b'x'*40, 'b.txt': b'y'*40})), Budget(total=60))
        self.assertIn('expanded_size_limit', small['limits_reached'])

    def test_bomb_like_metadata_rejected_without_allocating_a_bomb(self):
        data = bytearray(zip_bytes({'tiny.txt': b'harmless'}))
        central = data.index(b'PK\x01\x02')
        struct.pack_into('<I', data, central+24, 2*1024*1024)  # Claimed size only.
        result = scan_file(bytes(data), 'metadata.zip')
        self.assertIn('compression_ratio_limit', result['details']['archive']['limits_reached'])
        self.assertEqual(0, result['details']['archive']['expanded_bytes'])

    def test_corrupt_many_entries_unsafe_paths_and_unsupported_archives(self):
        bad = scan_file(b'PK\x03\x04incomplete', 'broken.zip')
        self.assertEqual('inconclusive', bad['details']['inspection_status'])
        huge_directory = zip_bytes({str(index): b'' for index in range(257)})
        self.assertIn('directory_limit', scan_file(huge_directory, 'many.zip')['details']['archive']['limits_reached'])
        traversal = scan_file(zip_bytes({'../../fixture.js': b'not code'}), 'paths.zip')
        self.assertEqual(1, traversal['details']['archive']['unsafe_paths'])
        self.assertNotIn('fixture.js', json.dumps(traversal))
        for data, name in ((b'7z\xbc\xaf\x27\x1cfixture', 'a.7z'), (b'Rar!\x1a\x07fixture', 'a.rar')):
            result = scan_file(data, name)
            self.assertIsNone(result['details']['archive']['encrypted'])
            self.assertEqual('inconclusive', result['details']['inspection_status'])

    def test_deadline_budgets_and_no_execution_or_path_extraction(self):
        self.assertIn('inspection_timeout', inspect_zip(io.BytesIO(zip_bytes({'note.txt': b'inert'})), Budget(seconds=-1))['limits_reached'])
        self.assertIn('inspection_timeout', inspect_pdf(pdf_bytes(), Budget(seconds=-1))['limits_reached'])
        with patch('zipfile.ZipFile.extract', side_effect=AssertionError('Never extract')), \
             patch('zipfile.ZipFile.extractall', side_effect=AssertionError('Never extract')), \
             patch('subprocess.Popen', side_effect=AssertionError('Never execute')), \
             patch('os.system', side_effect=AssertionError('Never execute')):
            for data, name in ((zip_bytes({'note.txt': b'private harmless fixture contents'}), 'a.zip'),
                               (pdf_bytes(b'/S /JavaScript /JS ()'), 'a.pdf')):
                result = scan_file(data, name)
                self.assertTrue(result['evidence'])
                self.assertNotIn('private harmless fixture contents', json.dumps(result))


class FileUploadTest(unittest.IsolatedAsyncioTestCase):
    async def test_streamed_temp_file_deleted_after_success_failure_and_size_rejection(self):
        import main
        for mode in ('success', 'failure', 'oversize'):
            with tempfile.TemporaryDirectory() as root, patch('tempfile.tempdir', root):
                upload = UploadFile(filename='safe.txt', file=io.BytesIO(b'harmless'))
                original = upload.read
                sizes = []
                async def read(size=-1):
                    sizes.append(size)
                    return await original(size)
                with patch.object(upload, 'read', side_effect=read):
                    if mode == 'failure':
                        with patch('core.file_scanner.scan_file_path', side_effect=RuntimeError('test-only failure')):
                            with self.assertRaises(RuntimeError): await main.scan_file_endpoint(upload, False)
                    elif mode == 'oversize':
                        with patch('core.file_scanner.MAX_FILE_SIZE', 4):
                            with self.assertRaises(HTTPException) as error: await main.scan_file_endpoint(upload, True)
                            self.assertEqual(413, error.exception.status_code)
                    else:
                        with patch('main.check_virustotal_file_hash', AsyncMock()) as provider:
                            result = await main.scan_file_endpoint(upload, False)
                            provider.assert_not_awaited()
                            self.assertEqual('not_requested', result['details']['reputation']['status'])
                self.assertTrue(upload.file.closed)
                self.assertTrue(all(size == 65536 for size in sizes))
                self.assertEqual([], list(Path(root).iterdir()))


class FileReputationTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.token = provider_overrides.set({'virustotal_api_key': 'synthetic-key'})
        self.addCleanup(provider_overrides.reset, self.token)
        self.requests = []
        self.reply = httpx.Response(404)
        def respond(request):
            self.requests.append(request)
            if isinstance(self.reply, Exception): raise self.reply
            return self.reply
        self.client = httpx.AsyncClient(transport=httpx.MockTransport(respond))
        self.addAsyncCleanup(self.client.aclose)
        self.sha = hashlib.sha256(b'harmless').hexdigest()

    async def test_consent_hash_only_and_404_never_clean(self):
        await check_virustotal_file_hash(self.sha, False, self.client)
        self.assertEqual([], self.requests)
        lookup = await check_virustotal_file_hash(self.sha, True, self.client)
        self.assertEqual('not_found', lookup['status'])
        request = self.requests[0]
        self.assertEqual('GET', request.method)
        self.assertEqual('/api/v3/files/' + self.sha, request.url.path)
        self.assertEqual(b'', request.content)
        self.assertEqual(5, request.extensions['timeout']['read'])
        result = apply_reputation(scan_file(pdf_bytes(), 'a.pdf'), lookup)
        self.assertEqual('use_caution', result['threat_level'])
        self.assertEqual('inconclusive', result['details']['inspection_status'])
        self.assertEqual('ok', result['details']['local_inspection_status'])
        self.assertNotIn('VirusTotal: Clean', json.dumps(result))

    async def test_error_statuses_timeouts_and_empty_stats_inconclusive(self):
        for code in (401, 403, 429, 500, 503, 302):
            self.reply = httpx.Response(code, headers={'Retry-After': '30', 'Location': 'https://untrusted.example.org'})
            result = await check_virustotal_file_hash(self.sha, True, self.client)
            self.assertEqual('inconclusive', result['status'])
            if code == 429: self.assertEqual(30, result['retry_after_seconds'])
        self.reply = httpx.ReadTimeout('test only')
        self.assertEqual('timeout', (await check_virustotal_file_hash(self.sha, True, self.client))['reason'])
        self.reply = httpx.Response(200, json={'data': {'id': self.sha, 'type': 'file', 'attributes': {'last_analysis_stats': {}}}})
        self.assertEqual('inconclusive', (await check_virustotal_file_hash(self.sha, True, self.client))['status'])
        self.reply = httpx.Response(200, json={'data': None})
        self.assertEqual('invalid_response', (await check_virustotal_file_hash(self.sha, True, self.client))['reason'])

    async def test_report_counts_are_observations_and_missing_key_makes_no_request(self):
        self.reply = httpx.Response(200, json={'data': {'id': self.sha, 'type': 'file', 'attributes': {
            'last_analysis_stats': {'malicious': 0, 'suspicious': 0, 'harmless': 2, 'undetected': 20}}}})
        lookup = await check_virustotal_file_hash(self.sha, True, self.client)
        self.assertEqual('reported', lookup['status'])
        result = apply_reputation(scan_file(pdf_bytes(), 'a.pdf'), lookup)
        self.assertEqual('no_warning', result['threat_level'])
        self.assertNotIn('VirusTotal: Clean', json.dumps(result))
        self.assertNotIn('confirmed threat', json.dumps(result))
        provider_overrides.set({'virustotal_api_key': ''})
        previous = len(self.requests)
        self.assertEqual('not_configured', (await check_virustotal_file_hash(self.sha, True, self.client))['reason'])
        self.assertEqual(previous, len(self.requests))
