# Bounded static file inspection / فحص الملفات الساكن المحدود

Research reviewed before implementation (2026-11-12):

- OWASP upload guidance: extension/type/signature checks are complementary;
  enforce upload and decompressed-size limits, never trust client MIME alone.
  https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html
- Python zipfile documents encrypted/unsupported ZIP handling and decompression
  pitfalls: https://docs.python.org/3/library/zipfile.html
- Microsoft describes macro-enabled extensions and VBA project storage:
  https://learn.microsoft.com/en-us/office/vba/library-reference/concepts/getting-started-with-vba-in-office
  https://learn.microsoft.com/en-us/openspecs/office_file_formats/ms-ovba/575462ba-bf67-4190-9fac-c275523c75fc
- PDF supports JavaScript and embedded files; these features are not themselves
  proof of malware: https://pdfa.org/files-inside-pdf/
- VirusTotal file reports are retrieved by hash, not by uploading contents:
  https://docs.virustotal.com/reference/file-info
  https://docs.virustotal.com/reference/files

Plan: stream uploads in 64 KiB chunks to a randomly named request-owned temporary
file, cap at 16 MiB, hash incrementally, close handles and delete on every exit.
Do not execute, mount, render, extract paths or upload file contents. Compare
bounded magic recognition with filename extension and optional declared MIME.
Distinguish known risky file capabilities from proof of malicious intent.

ZIP inspection uses a central-directory preflight before parsing, with 256 total
members, 512 KiB directory metadata, 8 MiB per expanded member, 32 MiB total
expanded bytes across nesting, depth three below root, and ratio limit 100:1 for
members above 1 MiB. Count actual bytes, not just advertised sizes; use a shared
five-second cooperative inspection deadline. Inspect nested ZIP signatures in
memory, never write member paths. Encryption, unsupported compression/formats,
ZIP64/multidisk, corruption, exhausted limits and incomplete checks are explicit
inconclusive states. No password guessing. RAR/7z/tar/gzip recognition does not
claim inspection support for their internals. Never generate a real zip bomb.

Detect OOXML packages and named vbaProject.bin parts without executing or parsing
VBA. PDF inspection is bounded static token analysis, including escaped PDF names
and limited Flate stream decoding, not a full validating PDF parser. Strings and
comments do not count as structural names. Unsupported filters/encryption or
invalid/truncated structures leave coverage inconclusive; absence of matched
tokens is never a safety guarantee. Legacy OLE macros are not fully inspected.

VT lookup requires explicit consent inside the reusable integration. GET only
/api/v3/files/{sha256}, verified TLS, no redirects/uploads, five-second operation
timeouts and bounded response reads. 404 means no report, never clean; missing
key, rate limit, malformed/incomplete stats, timeout and other errors remain
inconclusive. Zero detections are observations from an existing report, not proof
of safety; vendor detections are not independently confirmed malware. Do not log
headers, credentials, contents, filenames or provider response bodies.

Persist only scan metadata, never bytes or archive contents/names. Tests construct
small harmless fixtures: no real malware, executable payloads or bomb artifacts.
These are rule-based guidance, not a trained classifier or sandbox. Temporary
files cannot be guaranteed removed after a forced process/OS crash; normal and
exception paths must clean up. Resource limits are cooperative, not OS isolation.

الفحص ساكن ولا ينفّذ الملفات أو يفتحها ببرامجها. وجود وحدات ماكرو أو شيفرة
في PDF يستدعي الحذر ولا يثبت الضرر. النتائج غير المكتملة واضحة، ولا تعني
عبارة «لا يوجد تقرير» أن الملف سليم. لا تُرسل محتويات الملفات إلى المزوّدين.

## Verification / التحقق

From `engine/`:

```powershell
.\venv\Scripts\python.exe -B -m unittest discover -s tests -p test_file_inspection.py -v
.\venv\Scripts\python.exe -B -m unittest discover -s tests
```

From `laravel/`:

```powershell
php vendor/bin/phpunit --filter FileInspectionTest
php vendor/bin/phpunit --exclude-group live-engine
```

2026-11-12: 13 new file-specific Python tests passed. Full engine suite passed:
131 tests, one unrelated opt-in RDAP live test skipped. Three new PHPUnit tests
passed; full non-live Laravel suite passed: 90 tests / 704 assertions. Fixtures
are generated in memory by `engine/tests/file_fixtures.py`: inert ZIPs, named VBA
parts, minimal PDF structures and metadata-only encryption/large-size flags.
No real malware, runnable payload, actual zip bomb or live VT request was used.
Tests verify signatures, declared MIME/extension disagreement, disguised names,
OOXML macro parts, escaped/compressed PDF names, literal/comment false positives,
archive limits/encryption, no extraction/execution, streamed size enforcement,
temp deletion on success/error/oversize, consent and provider status handling.

Manual: upload a harmless PDF or ZIP, compare local format/extension/size/hash,
then inspect the detailed findings and incomplete states. Enable reputation only
with explicit consent and a configured key. No report must remain inconclusive.
The application limit is 16 MiB; PHP/proxy deployment limits can reject earlier
and must permit the desired upload size. No browser visual review or optional
full local-service integration suite was run. No environment credentials,
database schema or existing user records were changed. Process/OS termination
can bypass normal temporary-directory cleanup; full process isolation, legacy
OLE macro parsing, archive member malware inspection and non-ZIP decompression
are not claimed. PDF inspection remains heuristic and does not validate the
complete object graph or all filter chains.

Local PHP CLI currently reports upload_max_filesize=2M and post_max_size=8M.
Those deployment limits were not changed; the web server may therefore reject
larger uploads before Laravel's 16 MiB validation. The engine independently
enforces its 16 MiB maximum on streamed bytes.

## Changed files / الملفات المعدّلة

- `engine/core/file_scanner.py`, `engine/core/file_signatures.py`,
  `engine/core/file_archives.py`, `engine/core/file_pdf.py`, `engine/core/provenance.py`
- `engine/external/file_reputation.py`, `engine/external/apis.py`, `engine/main.py`
- `engine/tests/file_fixtures.py`, `engine/tests/test_file_inspection.py`,
  `engine/tests/test_master_features.py`, `engine/tests/test_scan_endpoints.py`
- `laravel/app/Http/Controllers/ScanController.php`
- `laravel/resources/views/scan/file.blade.php`, `laravel/resources/views/scan/result.blade.php`,
  `laravel/resources/views/components/file-analysis.blade.php`
- `laravel/lang/en/file.php`, `laravel/lang/ar/file.php`,
  `laravel/tests/Feature/FileInspectionTest.php`, `README.md`, `docs/FILE_DESIGN.md`
