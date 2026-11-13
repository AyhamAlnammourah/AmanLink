# Universal Smart Scan — design, detection table and limits

2026-11-13. Research: [PHP finfo_buffer](https://www.php.net/manual/en/function.finfo-buffer.php), [OWASP upload guidance](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html), [MDN Clipboard.read](https://developer.mozilla.org/en-US/docs/Web/API/Clipboard/read). Signature/MIME claims are insufficient security verdicts. Content-based routing is a deterministic heuristic, not a trained classifier or calibrated probability. Confidence is high/medium/low evidence strength only.

## Flow and privacy

One shared entry on home/workspace/profile. Authentication required as with existing scans. Text and one optional file are held in browser memory; no local/session storage or IndexedDB. Drag/drop, picker and explicit clipboard read/paste; no remote clipboard image URL fetch or HTML rendering. Clipboard read depends on browser permission/HTTPS; keyboard paste/picker remain. No-JS form detection works, but a file must be selected again on confirmation because the server never retains it between requests.

`App\Services\Scan\Detector` returns `DetectionResult {type,confidence,evidence,alternatives,routed_scanner}`. Detection reads at most 2048 bytes for signature/finfo, then bounded structure checks, local PSL/QR/OCR engine facts. It never queries reputation, registries, HIBP or Gemini. A short review step always precedes execution; ambiguous inputs require an explicit compatible scanner choice. Email addresses ask the HIBP consent question and never auto-run. Optional provider consent is separate from confirmation; registration lookup has its own consent.

The transient encrypted `auto_receipt` binds actor, original input/file fingerprint and filename, reviewed detection and bounded local OCR/QR material for ten minutes. It is returned to the browser/request only: no DB/cache/session/log storage, not a persistent file ticket or reusable URL. Original file must accompany execution; digest verification prevents changing bytes/name after review. Raw capture fields are excluded from validation flashing and infrastructure body logging must be disabled. Changed input requires new detection. No signed capture is exported to history/cases or indexed by Graphify. PHP upload and internal email/OCR temporary files are removed after use. No migration/new database type needed; one combined metadata-only history row and one normal scan credit per confirmed request, no per-part history spam. Detection does not charge credits; rate limits still apply. Logs contain enum routing/confidence/counts only.

## Detection table

| Content observed | Route | Alternatives/limits |
|---|---|---|
| One HTTP(S) URL, with scheme or public-suffix bare address | link | Message interpretation; bare domain also offers public registration, requiring consent |
| Unknown suffix/ambiguous header-like text | message proposal | Explicit one-tap choice, never silently resolve ambiguity |
| Valid email address alone | breach proposal | Explicit HIBP permission before any request; message alternative |
| At least two RFC-style headers, including an identity/transit header | email | Filename irrelevant; pasted headers become a short-lived internal email upload |
| Other sentences/messages | Message Lab | Existing offline URL checks, maximum five, no URL visits |
| Valid PNG/JPEG/WebP/still GIF with QR | QR | Code content analyzed without actions; image bytes/EXIF never sent to reputation services |
| Image with OCR text and QR | combined QR + Message Lab | Same-message domain comparison retained; per-part evidence + max-risk combined verdict |
| Image with text, no readable QR | Message Lab | File alternative; OCR review/override is required context, not identity verification |
| Image without usable QR/text or unavailable OCR | file proposal | Explicit missing-coverage note, never assume no hidden threat |
| Executable/ZIP/PDF/Office/APK/ISO/unknown binary | file | Original name retained for mismatch findings, routing follows content |
| Corrupt image, observed container/trailing structure mismatch | risky file | File inspection only; no rendering, mismatch alone is not confirmed malware |
| Typed text plus a file | combined proposal | Explicit choice to analyze both or a compatible part |

## Safety and limits

Text 10000 characters; one file <=16 MiB; images <=5 MiB/20 MP. Empty, invalid and oversized input rejected. PNG/JPEG/WebP/GIF are decoded locally into metadata-free pixels. Animated images do not silently become complete still-image coverage. QR uses existing pyzbar/OpenCV isolated decoding; OCR uses existing Windows-local OCR and can be unavailable on other hosts. OCR failures never discard successfully decoded QR evidence. Full paths, names, header values, QR payloads, OCR text and message text never enter persistent detection metadata.

ZIP structure checks reuse current bounded archive inspector: depth three, 256 entries, 8-MiB member, 32-MiB expanded total, ratio/time budgets. Excessive nesting/expansion is rejected; encryption/unsupported formats remain explicit coverage limits. No archive extraction to user paths, file execution, macros, browser rendering, mount or destination visits. Other archive formats are not claimed recursively inspected. **Magic bytes do not catch all polyglots or malicious content inside valid files.** Container checks catch only observed supported structural contradictions; original/client MIME and extension never choose an image/email route. A legitimate renamed image is still an image, with an extension-mismatch note; a PE disguised as a document routes to risky file inspection.

Universal orchestration remains in Laravel services, calling existing scanners/core rules. Maximum ten QR payloads, five URL reputation checks and one message/file part; provider consent is logged before dispatch. No silent HIBP checks on addresses inside messages. A failed/missing part keeps the combined result incomplete; an actual potential-threat finding is retained as partial guidance, otherwise no conclusive verdict is shown. There is no universal detection accuracy claim.

API: `POST /api/v1/scan/auto`, phase `detect` by default, then phase `run` with same inputs, `auto_receipt`, `confirmed`, optional compatible `scanner_override` and separate consent flags. Uses existing Sanctum scope/rate/error/quota protections; expert detection evidence is website-only, while the same DTO/service is reusable by future mobile share UI. OpenAPI is extended with this two-step contract. Missing engine configuration fails closed; no secrets are changed to bypass it.

## Implementation and verification

PHP services: `DetectionResult`, `Detector`, `UniversalScan`, `UniversalPresentation`. Existing link/file/email/domain/breach/QR services are called without per-part persistence; `MessageScan` gained a backward-compatible `persist=false` option for universal orchestration while retaining user-bound QR comparison and consent receipts. Only the aggregate service records history; supported legacy DB scanner enums remain unchanged, and the history label uses its `analysis_mode=universal`. Actual strongest-part evidence is prioritized in the aggregate display; a matching part supplies the recommended action. HIBP attribution/results remain transient. No raw snapshots/case/feedback captures are offered through this flow.

Python `core/universal_probe.py` reports local facts only; private `/extract/auto-text` and `/extract/auto-probe` endpoints are protected by the same engine guard. The file body is streamed to an owned temporary directory, always removed on response/failure. Signature input is 2048 bytes, with a separate bounded PE-offset check; images are verified, EXIF-oriented and copied into fresh PNG pixels. Large decoded images are downsized for existing QR/OCR budgets; fine text/codes may be missed. GIF animation is explicitly limited to file inspection. Reaching the 10000-character OCR budget marks coverage incomplete. Corrupt/unsupported structures are rejected or routed as limited static files, never guessed clean. Original file still accompanies run, bound by hash/name; an expired/policy-changed/other-user/tampered review is rejected.

The client never uses HTML injection, object-URL media previews, or local/session/IndexedDB storage. Result DOM uses text nodes; files are never displayed. Paste reads only on an explicit gesture, never HTML or remote image URLs. Unknown clipboard support/permission shows a fallback hint. Every step works without JS: detection returns a server review form; reselect the same file because it was not retained. Checkboxes start unchecked; ambiguous inputs have no preselected interpretation. JS supplies loading/disabled buttons, an accessible status message and restored state after back-navigation; RTL and reduced-motion CSS supported. Existing individual tools remain available.

Combined and single results retain the shared incident-response guide and local-voice read-aloud button. The strongest actual part supplies its action/steps, while aggregate bank/telecom/government warnings and verified directory reporting channels remain available. For example, a threatening file combined with a bank-impersonation message keeps file-specific steps and the bank-secret warning. This does not verify the sender or publish unverified reporting contacts.

### Commands

From `laravel/`: `php vendor/bin/phpunit --filter UniversalScanTest --no-progress`; full regression: `php vendor/bin/phpunit --exclude-group live-engine --no-progress`.
From `engine/`: `.\venv\Scripts\python.exe -m unittest tests/test_universal_probe.py`; full: `.\venv\Scripts\python.exe -m unittest discover -s tests`.
Optional Windows-local live OCR: set process-only `AMANLINK_LIVE_OCR_TEST=1`, then run `tests.test_universal_probe.UniversalProbeTest.test_live_windows_ocr_on_harmless_generated_qr_and_text` with the same unittest interpreter. It uses a generated QR/text picture and no external service; no .env is changed.
From root: `node --test (Get-ChildItem laravel/tests/browser -Filter '*.test.mjs' | ForEach-Object FullName)`; disposable PostgreSQL: `docker compose run --rm phpunit php vendor/bin/phpunit --configuration phpunit.pgsql.xml --filter UniversalScanTest --no-progress`.

For local visual checks use `php artisan serve` (or Laravel's static-asset-aware router), not a raw index.php-only router that also intercepts CSS/JS requests. Sign in normally, use the shared home/workspace input, review/override if needed, leave providers off, then confirm a harmless input. Test a standalone synthetic email address and verify no HIBP request before its separate permission. Never use real credentials/messages in test fixtures. Mobile clients must repeat the original multipart file on run and never persist the receipt. No native share-sheet app is built by this server task.

### Known limits

One file per request; 10000 combined message characters, standalone URLs 2000. Multiple files/oversized input are rejected, not silently selected. Only supported structures are checked; compressed/encrypted/unknown formats and animation retain coverage caveats. OCR is Windows-local and language-pack dependent, not a screenshot identity/content authenticity check. Public-suffix validation is offline; explicit HTTP URLs can still name private hosts because lexical analysis never visits them. Registration choice explicitly requests the existing registry lookup, and redirect expansion is not implicitly enabled. Embedded URLs are locally analyzed up to five; QR destination reputation is bounded to five overall URL requests. Overall execution has a 120-second pre-part scheduling budget plus existing per-service deadlines; not a hard kill deadline for an in-flight service. Detection/confirmation upload twice to avoid storing files server-side; no-JS users must select the file again. A metadata record's fallback caution value is not a conclusive verdict; availability is separate. Infrastructure body logging/APM/backups and browser BFCache need operator review. No calibrated detection accuracy, comprehensive polyglot protection or WCAG certification is claimed.

## Measured verification (2026-11-13)

Final full Laravel SQLite: 227 tests / 2941 assertions passed; final PostgreSQL UniversalScanTest: 17 / 232 passed. Full Python: 215 total, 213 passed, two opt-in live tests skipped. The Windows-local OCR + QR integration was also run separately and passed on a harmless generated screenshot. Node browser-unit suite: 23 passed. Actual guest desktop/mobile inspection found no horizontal overflow or console warning/error; guest submission stayed local. Temporary servers, browser tab and disposable test database services were stopped. Authenticated live Google/provider scans were not exercised; configuration guards were not bypassed. Detailed files/operations and Graphify verification are in WORK_LOG.md.
