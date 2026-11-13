# Bounded multi-code QR decoding / فك رموز QR ضمن حدود

Basis reviewed 2026-11-13:
- https://docs.opencv.org/4.x/de/dc3/classcv_1_1QRCodeDetector.html
- https://github.com/NaturalHistoryMuseum/pyzbar
- https://pillow.readthedocs.io/en/stable/reference/Image.html
- https://www.rfc-editor.org/rfc/rfc3966 (tel), RFC 5724 (sms), RFC 6350 (vCard)
- https://github.com/zxing/zxing/wiki/Barcode-Contents (Wi-Fi conventions)

Use independent pyzbar and OpenCV detectors, including multi-code decoding,
bounded resizing, grayscale/contrast/threshold variants and rotation fallback.
Deduplicate payloads between retries/backends; distinguish unique decoded payloads
from detected image regions. Never claim every code was found. Missing decoder,
partial decoding, encoding failures, timeouts and code limits are explicit.

Image bound: 5 MiB input, still JPEG/PNG/WebP, 20 MP before load, at most 2 MP
working pixels, 10 unique payloads of at most 8192 Unicode characters. Apply EXIF
orientation and copy pixels into a metadata-free RGB image. Decode in a separate
process: cooperative retry budget five seconds, hard parent timeout eight seconds.
Kill timed-out native decoding; never leave work running in an abandoned thread.
No image copies are saved. Framework temporary upload spools are closed on all
paths; OCR's existing request-owned image directory is deleted by its context.
Pipes and in-memory pixel buffers are request-only. No payloads in logs/errors.

Classify URL, Wi-Fi, vCard/contact, SMS, tel and payment URIs separately, with
authenticator secrets suppressed. Never join Wi-Fi, import a contact, compose or
send a message, dial, pay, follow a URI or expand a shortener. URLs reuse offline
link rules; show the complete escaped decoded URL (wrapping, no truncation) before
any optional action. Credentials/secrets in URLs require redaction: do not expose
or forward a userinfo password merely to satisfy a full-URL preview. Indicate
when a credential-bearing URL cannot safely be displayed in full.

Existing external reputation checks stay consent-gated and apply only to valid
ordinary web URLs, never Wi-Fi/contact/payment secrets. Preserve comparison with
reviewed message text by sharing this decoder with screenshot QR extraction;
pass up to five complete decoded web destinations, flag coverage limits rather
than inventing a match for unreadable/omitted codes.

Consented reputation calls run concurrently, with an 18-second deadline per
provider/URL, so five URLs cannot multiply latency into sequential provider
timeouts. Missing, failed, pending or timed-out checks are explicit unavailable
evidence in both languages, associated with the decoded code. No live provider
requests are used in regression tests. The local decoder never opens a URL;
consented reputation providers may themselves inspect submitted destinations.

Persist counts, type labels and availability only. No image, decoded URL, SMS,
contact data, payment target or credential in history/case snapshots. Existing
stored records are not rewritten. Tests generate harmless QR images in memory
for rotations, contrast, multiple codes, metadata, limits and URI categories.

حدود الفحص: لا تُزار الروابط ولا يُنفّذ أي إجراء من محتوى QR. قد تفشل قراءة
رموز تالفة أو صغيرة؛ الفشل غير حاسم وليس حكمًا بالضرر. تُعرض الوجهة قبل
أي إجراء، ولا تُحفظ الصورة أو الوجهات أو الأسرار في السجل أو الحالات.

## Changed files

- Engine: `core/qr_decode.py`, `tools/qr_decode_worker.py`, `core/qr_scanner.py`,
  `core/qr_payload.py`, `core/screenshot_reader.py`, `core/message_analyzer.py`,
  `core/provenance.py`, `main.py`, `tests/test_qr_hardening.py`.
- Laravel: `app/Services/QrPrivacy.php`, `app/Services/CaseReports.php`,
  `app/Http/Controllers/{ScanController,MessageController,CaseController}.php`,
  `resources/views/components/{qr-results,qr-comparison,save-case}.blade.php`,
  `resources/views/scan/{qr,result}.blade.php`, `lang/{ar,en}/qr.php`,
  `public/js/safety.js`, `tests/Feature/QrHardeningTest.php`.
- Documentation: this note and the QR feature row in `README.md`.

## Test commands and manual verification

From `engine/`:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests
```

From `laravel/`:

```powershell
php vendor/bin/phpunit --exclude-group live-engine
```

From repository root:

```powershell
node --check laravel/public/js/safety.js
```

Generated images exercise 90-degree/arbitrary rotation, low contrast, two codes,
shortener evidence, missing pyzbar fallback, EXIF removal and native timeout.
Other tests cover typed payloads, hidden credentials, malformed SMS URIs, API
consent and limits, unavailable reputation evidence, upload closure on success
and error, cross-modal partial coverage, full escaped URLs, Arabic rendering and
metadata-only history/cases. Laravel tests use an isolated in-memory database.

Final results (2026-11-13): Python 153 tests, OK with one opt-in live RDAP test
skipped; Laravel 97 tests / 759 assertions, all passing; JavaScript syntax check
passed. Live-engine PHPUnit group was excluded; no production database was used.

Manual check: open `/scan/qr`, upload a harmless two-code image without consent,
and verify both complete URL previews without clickable destinations. Repeat in
Arabic. Test a Wi-Fi QR (password stays hidden), a blank/invalid image
(inconclusive), and the camera on localhost/HTTPS (explicit start/stop/review).
In Message Lab, upload a screenshot with visible text and a different QR domain:
comparison should remain caution rather than proof of phishing.

## Known limitations

- No decoder can establish that every symbol was found. Tiny, severely damaged,
  unusual/non-UTF-8 or dense codes may remain unreadable; limits are explicit.
- Duplicate payloads are deduplicated; reported regions are not a reliable count
  of distinct physical symbols. No QR location overlay is provided.
- Browser camera retains the existing single-code jsQR flow; server image upload
  provides pyzbar/OpenCV multi-code inspection. Camera needs localhost/HTTPS.
- Typed content indicates declared fields, not Wi-Fi ownership, verified contacts,
  telephone charges or authentic payees. Payment schemes are a bounded allowlist.
- Full URL previews are suppressed for recognized credential fields. Automatic
  detection cannot recognize every possible secret hidden in an arbitrary path.
- Cross-modal comparison retains five destinations of at most 2,000 characters;
  omitted/unread destinations are flagged. Existing OCR is Windows-specific.
- Previously stored records are not rewritten. No manual browser/camera session
  or live reputation-provider integration was performed during this task.
