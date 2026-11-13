# AmanLink security checklist

Reviewed 2026-11-13 (Asia/Amman). This is a code/configuration review with regression tests, not a penetration-test certificate. See SECURITY_DESIGN.md for assumptions and references.

## Release blockers — do not mark these as resolved

- [ ] **Local bridge credential is still the documented placeholder.** Only the boolean “non-placeholder configured” was inspected; no credential value was printed. Laravel now refuses to dispatch with it, and the engine rejects it even if supplied correctly. The owner must configure a strong matching secret through their approved secret-management process. `.env`, `APP_KEY` and `ENGINE_API_SECRET` were not modified. Automated tests use isolated synthetic settings, never a production authentication bypass.
- [ ] **Laravel 11.57.1 has four current Composer advisories.** Laravel 11's [official security support ended on 2026-03-12](https://laravel.com/docs/11.x/releases). No framework-major migration was silently performed. A supported framework upgrade and regression pass are required before claiming a clean production dependency audit. `composer audit --locked` remains a failing release check. Debug-page, signed-URL path-confusion and email-validation advisories remain recorded; local mitigations are not represented as upstream fixes.
- [ ] Host firewall/reverse-proxy ACLs and production TLS/limits must be applied by the deployment operator. Application guards alone do not prove external ports are unreachable.

## Universal Smart Scan (2026-11-13)

- Local content/signature/structure detection precedes execution. Private engine probes share the engine secret/network guard; no public provider request during detection. File extensions and client MIME never select the scanner. The first signature read is 2048 bytes, followed by bounded structure checks.
- Detection is rate-limited separately and free; confirmed execution uses existing quota/credit protection and stores one metadata-only aggregate. HIBP and registration lookup require their own unchecked permissions. Generic provider permission never authorizes HIBP.
- Review receipts are authenticated encrypted, user/input/name/policy-bound and expire after ten minutes. They contain transient detection material and must not enter browser storage, logs, APM, cache or mobile persistence. Files must be uploaded again; no server-side raw-input review cache. Replaying an otherwise valid receipt does not bypass quota.
- Text is limited to 10000 characters, standalone URLs to 2000, uploads to 16 MiB and images to 5 MiB/20 MP. Engine multipart body cap is 17 MiB. Existing bounded ZIP inspection rejects excessive expansion/nesting; unsupported/encrypted formats remain incomplete. Images are metadata-free before QR/OCR. Owned temporary files are deleted, never executed/rendered.
- Unified results preserve actual part evidence, explicit unavailable coverage, bank-secret warnings, incident steps and local-voice speech behavior. Raw per-part material is transient; expert details remain website-only. No raw case/feedback capture is created by universal scanning. Tests include renamed files, corrupt/mixed images, standalone-email consent, receipt tampering, cleanup and quota/refund checks.
- Magic/structure checks cannot establish that a valid file is harmless or catch every polyglot. OCR availability/language packs and host/reverse-proxy upload limits are deployment dependencies. See UNIVERSAL_SCAN.md and WORK_LOG.md for measured tests and remaining limits.

## Authentication, authorization and routes

- [x] Laravel web routes retain CSRF middleware; a test enables the real check and verifies missing-token rejection and matching-token acceptance. OAuth callbacks remain GET plus Socialite state verification; no `stateless()` or TLS bypass added.
- [x] Google OAuth uses fixed HTTPS endpoints; optional Facebook provider uses the same egress guard. Redirects are disabled **before** Guzzle's redirect handler. DNS addresses are public-only and pinned with CURLOPT_RESOLVE while preserving URL host/TLS validation. Token POSTs are not retried; existing bounded safe-GET retry remains.
- [x] Admin access requires the configured verified Google identity and rejects suspension. Provider-key/account-limit changes additionally require recent same-account Google confirmation (five minutes). Existing exports have the same confirmation gate. Admin forms discard rejected/unknown values instead of flashing secrets into sessions; credential changes are encrypted and audit metadata contains no keys.
- [x] Scan POST limits: 20/minute per account aggregate, 20/minute per account+route, 60/minute per IP. Existing daily quota/reservation/refund controls remain.
- [x] OCR/image privacy: 5/minute per account, 30/minute per IP. OAuth starts/callbacks: 10/minute per IP+route. Admin group: 60/minute per account; other existing form/export limits remain. GET scan pages do not consume scan limits.
- [x] Engine POST limits: 120/minute per private peer+path, OCR 30/minute. Bounded 2048-entry in-memory accounting stores no input bodies. These are **per worker**, not a distributed rate-limit guarantee; web rate limits remain the user-specific control.

## Sessions and browser protections

- [x] Server-side session payload encryption enabled; cookies are HttpOnly and SameSite=Lax (OAuth compatible). Secure cookies are forced in production and on HTTPS. Existing plaintext sessions may be invalidated once when this setting changes; no APP_KEY rotation was done. Production debug output is forced off in code without changing .env; HTML/JSON exception responses never expose exception text or request traces, including 403/419 cases.
- [x] Enforced CSP: self-hosted scripts only; no inline script/eval, objects, framing or base elements. Only trusted Google avatar hosts and browser HIBP range calls are additionally allowed. The fixed accounts.google.com origin is allowed for form-navigation redirects so POST-initiated reauthentication is not blocked by browsers enforcing form-action on redirects. Camera/microphone permissions stay self-only so QR/voice functions remain available; geolocation disabled.
- [x] CSP permits inline **styles only** because existing views and JS use dynamic style attributes. This is a documented compatibility exception, not permission for inline JavaScript.
- [x] `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY` and Permissions-Policy apply to dynamic responses, including error/JSON responses. PHP's X-Powered-By header is removed for these responses.
- [x] HSTS `max-age=31536000` only on HTTPS; no preload or includeSubDomains commitment. Local HTTP remains usable. Only loopback proxies are trusted for forwarded scheme information.
- [x] Offline HTML includes an enforced self-only-script CSP meta policy and no-referrer meta tag; the service-worker shell version was advanced. No inline handlers/eval were found in the shipped views/vendor scripts during the compatibility source check.
- [ ] Static files/offline HTML bypass Laravel middleware on typical servers. CSP/referrer meta tags help the offline document but cannot supply HSTS/nosniff/framing response headers; the reverse proxy must apply equivalent headers to static responses. PHP `expose_php=Off` is recommended. No host/server configuration was silently changed.
- [ ] CSP functionality was checked through source/regression tests; this task does not claim an exhaustive real-browser console/QR-camera visual audit.

## Uploads, length limits and availability

- [x] PHP checks genuine PNG/JPEG/WebP signatures and dimensions (20 MP) rather than trusting name/MIME claims; maximum image 5 MiB. The gateway repeats validation for service/API reuse and closes streams. Arbitrary file scanning intentionally accepts risky formats to analyze them; it uses actual signature/extension comparison in the existing engine, not an extension allowlist that hides executable risk.
- [x] Engine image parsers actually decode bounded image bytes; OCR rejects animated images, strips metadata into a temporary pixel image and deletes it. OCR UploadFile now closes in `finally`, including validation failures. Existing QR isolation, archive/PDF/macro limits and file temp cleanup remain tested.
- [x] File scanning: 16 MiB, streamed SHA-256/temp analysis, no execution. Email: 5 MiB; gateway requires recognizable RFC-style headers and rejects NUL in the header section (there is no universal `.eml` magic signature).
- [x] ASGI streaming body caps execute before multipart parsing/spooling: file endpoint 17 MiB including envelope, evaluation 12 MiB, other requests 6 MiB. Both declared and actual byte counts are checked, including missing/false Content-Length; upload body deadline 30 seconds. Lower per-file checks still apply. No raw body is buffered by the guard.
- [x] Existing scalar request length limits retained; individual engine QR URLs capped at 2000 chars and directory hosts at 253 chars, with bounded list sizes. Engine 422 responses omit rejected input values entirely.
- [x] Network-policy rejection raises a real transport error; it never fabricates a provider response or safe result. Existing provider error/unavailable rendering is retained; a comprehensive provider-coverage/verdict audit is outside this hardening pass. Removed the legacy hard-coded phone “sample report”: valid numbers without an actual lookup now return unknown, including the former demonstration number.
- [ ] Configure web-server/PHP body sizes, upload temp volume permissions and read timeouts consistently. App controls cannot stop the network server accepting a connection or an upstream proxy buffering a body first.

## Outbound network / SSRF inventory

- [x] Offline lexical link analysis does not fetch the submitted URL. File analysis does not execute files. Provider/reference fetches use explicit HTTPS port 443 and prohibit credentials in the URL, environment proxies and implicit redirects.
- [x] Separate `/scan/redirects` tool requires authenticated, non-suspended user consent before contacting destinations. A fresh isolated interpreter (minimal environment, no credentials, no files, no bytecode output) performs public-DNS-pinned GET header observations. HTTP:80/HTTPS:443 only, TLS verification, original Host/SNI, every hop rechecked, no cookies/auth/referer/proxy, five redirect edges, five-second total parent deadline with kill/reap, four concurrent workers per engine process, 16-KiB unbuffered header cap per response and zero body reads. No rendering/JS/meta-refresh, no result persistence. Consent receipt type/version/time only; POST no-store response, no raw input session flash. This is process isolation, not an OS sandbox/firewall; see [design and limits](REDIRECT_ANALYSIS_DESIGN.md).
- [x] Engine `PublicHTTPTransport`/`PublicAsyncHTTPTransport`: bounded A+AAAA lookup, reject mixed public/private responses, loopback, private, link-local, CGNAT, multicast, reserved and IPv6 transition/embedded bypass ranges; pin the selected IP, preserve original Host and certificate/SNI validation. A second DNS answer cannot change the socket destination.
- [x] RDAP bootstrap/results and IANA ccTLD discovery use that transport. Each of at most three redirect hops is rechecked; HTTPS downgrade and nonstandard ports are blocked. Existing 5-second HTTP timeouts, response cap, cooldowns and metadata-only cache remain. DNS adds its own bounded resolution budget.
- [x] ccTLD WHOIS discovers its host from IANA, then resolves public-only and connects to the pinned IP on port 43 (5-second timeout), never re-resolving at the socket step.
- [x] Directory maintenance retains public-IP-pinned HTTPS HEAD requests, original TLS hostname, vetted redirect hosts, maximum four hops/24-second worker ceiling, no response bodies. Shared address checks now reject transition-range bypasses too.
- [x] VirusTotal, Safe Browsing, Gemini and HIBP clients use public pinned async transports, fixed API origins, TLS verification and disabled environment proxies. Their original explicit consent gates remain; consent ledger still records permission before dispatch.
- [x] Laravel engine bridge is the **explicit private-network exception**: only loopback/RFC1918/ULA addresses; reject public, metadata/link-local, unspecified and mixed destinations before reading/attaching credentials. Hostnames are pinned with CURLOPT_RESOLVE; IPv6 literals supported. Remote private endpoints require HTTPS; plaintext HTTP is allowed only on loopback. No redirects, proxies or debug tracing. Operation paths are constrained to scan/extract/internal endpoints.
- [ ] PHP's trusted fixed-origin OAuth/configured-engine DNS lookup uses the system resolver; its OS resolver timeout is not a configurable application deadline. HTTP connection/read timeouts remain set. Firewalled deployments should additionally enforce egress DNS/connection policy. Private-engine hostnames currently resolve A records; use an IPv6 literal for IPv6-only engines.

## Engine network and secret boundary

- [x] Mobile `/api/v1` terminates at Laravel; no engine address/credential is returned. Sanctum bearer-only tokens (no web-session fallback), finite expiry, explicit mobile abilities, owned revocation and per-token/account/IP throttles. Existing shared scan services/consent/atomic quota logic retained; expert details stay web-only. Google RS256 verification uses fixed-origin pinned public keys, strict platform audiences/presenters, issuer/time/verified-email checks and subject-based identity binding. No email-only account takeover. Push identifiers encrypted/hidden and cascade with revoked tokens; reports/history are owned metadata projections. Every API error is bilingual/generic/no-store, including missing Accept headers. See [API design, limitations and release blockers](MOBILE_API_V1_DESIGN.md).

- [x] Official launcher binds 127.0.0.1; direct `python main.py` refuses public/unspecified bind addresses and disables reload/access logging/proxy-header trust. Private RFC1918/ULA binds are permitted explicitly. CLI deployments must use the documented equivalent flags.
- [x] An outer ASGI guard rejects non-private socket peers (including health checks), independently of spoofed X-Forwarded-For. All non-health paths require a nonempty, non-placeholder secret. Docs/OpenAPI endpoints are disabled.
- [x] Secret comparison uses `hmac.compare_digest` on bytes; no default-key bypass or ordinary equality comparison remains in the legacy verification helper. Header/config sizes are bounded, and provider overrides stay context-local/reset after each request.
- [ ] Anyone explicitly routing the engine through a private reverse proxy must preserve this boundary and keep the engine off public routing. No firewall rules, cloud routing or operator secrets were changed by this task.

## Logging and secret handling

- [x] No .env or key changes. Default Laravel exception reporting is replaced with exception-class-only records; scanner/OAuth reports retain only safe categories/status/reference. No exception text, SQL bindings, request bodies or transport headers are logged by these application paths. User model serialization hides remember tokens and provider subjects; provider models already hide encrypted key fields.
- [x] HTTPX/httpcore transport logs and engine access logs are suppressed to avoid URL/header leakage. Error responses omit input echoes. Existing technical views/export projections redact secret fields and exclude provider credentials and raw input. Provider-secret validation does not flash any submitted value.
- [x] Audit artifacts contain public package/version/advisory data only. Synthetic fixtures are explicitly test-only; no real malware, provider keys or user data were submitted in tests.
- [ ] Host/proxy access logs, PHP/ASGI infrastructure logs, APM and backups need operator review. Application filters do not sanitize arbitrary third-party/custom loggers or logs outside this process.

## Dependency audit evidence

| Audit | Result |
|---|---|
| Composer locked packages, Laravel 11.57.1 | **FAIL:** 4 advisories in laravel/framework; [composer-audit.json](composer-audit.json) |
| Installed Python environment, 39 packages | No known vulnerabilities reported; [pip-audit.json](pip-audit.json) |
| Original declared Python pins | **FAIL:** 83 advisory entries in python-multipart 0.0.20 (12) and Pillow 11.0.0 (71); [pip-audit-requirements.json](pip-audit-requirements.json) |
| Updated declared Python pins, 13 packages | No known vulnerabilities reported; [pip-audit-requirements-after.json](pip-audit-requirements-after.json) |

Python pins now match the already-installed, tested runtime (FastAPI 0.162.2, Uvicorn 0.54.0, multipart 0.0.33, Pillow 13.0.0, etc.); no runtime package installation/downgrade occurred. The declared-pin audit uses `--no-deps --disable-pip`; the separate installed-environment audit covers the installed transitives. This is not a hash-locked fresh-install supply-chain guarantee. Composer advisory blocking was restored; `composer update --lock --no-install --no-scripts` refreshed only lock metadata, changed no package versions and still reported the four advisories. `composer validate` passed. Never waive advisories to make this checklist green.

## Reproduce tests and audits

From `laravel/`:
```
php vendor/bin/phpunit --exclude-group live-engine --no-progress
php vendor/bin/phpunit --filter SecurityHardeningTest --no-progress
composer validate --no-check-publish --no-interaction
composer audit --locked --format=json --no-interaction
```
From `engine/`:
```
.\venv\Scripts\python.exe -m unittest discover -s tests
.\venv\Scripts\python.exe -m unittest tests/test_security.py
```
From repository root (PowerShell):
```
node --test (Get-ChildItem laravel/tests/browser -Filter '*.test.mjs' | ForEach-Object FullName)
uvx pip-audit --path engine/venv/Lib/site-packages --format json --progress-spinner off
uvx pip-audit --requirement engine/requirements.txt --no-deps --disable-pip --format json --progress-spinner off
docker compose up -d --wait postgres
docker compose run --rm phpunit php vendor/bin/phpunit --configuration phpunit.pgsql.xml --exclude-group live-engine --no-progress
docker compose down
```
Measured results: full SQLite 171 tests / 1901 assertions; final CSP/data-rights/security targeted 33 / 356. Full PostgreSQL 168 / 2648 plus targeted OAuth/admin/security 34 / 419, and final proxy-cookie/security 16 / 204. Full Python 181 passed (one live test skipped); Node 15 passed. Real loopback smoke checks verified web CSP/nosniff/no-referrer/HttpOnly and engine unauthorized rejection without provider calls or exposing cookie/credential values. Temporary servers were stopped. Composer validate passed; Composer audit intentionally remains failing with four advisories.

The Docker service is a disposable database only; do not run tests against live SQLite or purge real accounts. Exact test counts/results and any unrun checks are recorded in WORK_LOG.md. No live-provider scanner test is claimed. Composer/PyPI audits do not cover vendored JS, native runtimes, OS packages or unknown vulnerabilities.
