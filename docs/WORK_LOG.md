# AmanLink work log

## 2026-11-15 — Restore the seventh scan workspace tool

### Summary
- Compared the scan workspace with the existing authenticated scan routes and found that the hand-built card list omitted the registered domain-registration check. The backend already exposes seven specialist types; this was a presentation omission.
- Added the missing domain registration card with the existing RDAP lookup and supported WHOIS fallback, search terms, and a clear statement that registry nameservers do not constitute a DNS check.
- Adjusted the responsive card grid for seven tools. No backend routes, scan services, or scan behavior changed.

### Changed files
- `laravel/resources/views/scan/index.blade.php`
- `laravel/public/css/app.css`
- `laravel/tests/Feature/ProductPassTest.php`
- `docs/FRONTEND_BEHAVIOR_CONTRACT.md`, `docs/WORK_LOG.md`

### How to test
- Focused card regression: 1 test / 7 assertions passed.
- Full SQLite PHPUnit suite: 254 tests / 3,132 assertions passed; 11 skipped.
- `git diff --check` passed. Graphify refresh and query: pending.

### Known limitations
- There is no standalone DNS scan in the existing backend. The new card labels the supported RDAP/WHOIS registration lookup and its returned registry metadata accurately.

## 2026-11-15 — New frontend foundation

### Summary
- Rebuilt the public landing page, shared navigation/footer, scan workspace, result summary, shared styles, favicon, and offline surface around a distinct midnight navy, electric blue, cyan, and white identity based on the supplied brand board.
- Removed the scan-everything widget and specialist scan links from the public landing page. Guests see a sign-in action; scan routes remain protected by the existing authentication middleware.
- Moved the unified scan entry below the specialist choices inside the authenticated workspace. Preserved the existing scan forms, API routes, consent flow, and JavaScript hooks.
- Removed retired stylesheets, font assets, screenshot baselines, UI snapshots, and previous design/handoff notes. Rebuilt the Graphify corpus after cleanup so those notes no longer appear in code-graph queries.
- No controller, service, route, or engine code changed in this frontend task.

### Changed files
- `laravel/public/css/app.css`, `laravel/public/favicon.svg`, `laravel/public/manifest.webmanifest`, `laravel/public/offline.html`, `laravel/public/service-worker.js`
- `laravel/resources/views/home.blade.php`, `layouts/app.blade.php`, `components/legal-footer.blade.php`, `components/experience-result.blade.php`, `components/smart-entry.blade.php`, `scan/index.blade.php`, `scan/history.blade.php`, `errors/friendly.blade.php`
- `laravel/public/js/offline.js`, `laravel/public/js/app.js`, `laravel/public/js/safety.js`, `laravel/public/js/universal.js`
- `laravel/tests/Feature/AuthenticationTest.php`, `ProductPassTest.php`, `UniversalScanTest.php`, `RedirectAnalysisTest.php`, and `tests/browser/legal-public-shell.test.mjs`
- `docs/WORK_LOG.md`, `docs/FRONTEND_REBUILD_DESIGN.md`, `docs/FRONTEND_BEHAVIOR_CONTRACT.md`, `docs/build_complete_report.py`

### How to test
- Full Laravel SQLite suite: `php -d auto_prepend_file=vendor/autoload.php vendor/phpunit/phpunit/phpunit --no-configuration --no-progress tests` — 253 tests, 3,125 assertions passed, 11 skipped.
- Focused homepage/navigation/auth tests passed (3 tests, 56 assertions); footer/authenticated workspace regressions passed (3 tests, 75 assertions); redirect-result privacy/presentation test passed (1 test, 22 assertions).
- Browser-shell suite: `node --test tests/browser/legal-public-shell.test.mjs` — 5 passed. `node --check` passed for `app.js`, `universal.js`, `offline.js`, and `service-worker.js`; Blade cache and PHP syntax checks passed.
- `git diff --check` passed. No retired visual baseline/screenshot references remain in the active front-end notes or report builder.
- `docs/build_complete_report.py` was updated to remove dependence on deleted screenshots, but Python syntax execution could not run because no Python interpreter is installed in this environment.
- `graphify update . --force --no-cluster` rebuilt the local graph without an LLM: 2,935 nodes / 6,045 edges. Queries indexed the new frontend design note. Fourteen stale Graphify AST cache entries for retired design references were purged; retired design names and screenshot paths are absent from the active graph, cache, frontend notes, and report builder.

### Known limitations
- Automated browser screenshot capture is unavailable in this environment; visual review at phone, tablet, and desktop widths remains outstanding.
- The repository has no local font files. The redesign uses system UI fonts without a CDN; licensed brand-selected font files can be added later.
## 2026-11-13 — Mobile API v1 (implementation and verification)

### Summary
- Added Laravel `/api/v1`: Google ID-token exchange, seven scan routes, me/credits/limits, owned paginated history, optional encrypted push registrations, owned categorical reports, logout and token list/revoke, public versioned OpenAPI. Engine remains private; no engine URL/secret, raw technical JSON/headers/RDAP/weights, or signed website case/feedback captures are exposed. Website routes/OAuth state unchanged.
- Sanctum 4.4.0 newly installed, firebase/php-jwt 7.2.1 explicitly required (already transitive before this task). Composer constraints corrected in composer.json after Windows stripped caret arguments; final selected versions correct. Laravel remains 11.57.1. Advisory blocking retained. Composer validate passed; audit still reports the same four framework advisories, none for the API libraries. No .env, APP_KEY or ENGINE_API_SECRET changes.
- Google RS256 signature from pinned fixed-origin public JWKS, bounded key cache/refresh cooldown; strict issuer/audience/platform presenter/time/subject/verified-email. Separate Android/iOS configuration without website fallback. Subject-based existing-account reuse; portable unique binding for mobile races, no email-only merging. Suspended/pending-deletion accounts blocked, never restored through mobile. Google ID tokens not stored/logged.
- Finite max-30-day hashed mobile-only tokens, max ten/account; sixty requests/min/token, account/IP caps, shared scan limits/atomic credits/Amman daily reset and refunds. Bearer only; web session ignored. Explicit token revocation and account soft deletion remove linked push registration via FK cascade. Scheduled expired-token prune 00:35 Asia/Amman with 24-hour cleanup grace; no scheduler/account purge executed.
- Reused all seven existing Scan services without modifying Python or engine contracts. Normal-only bilingual projection includes actual evidence (up to three), explicit incomplete states, QR URL previews, transient HIBP breach metadata/attribution. Domain age alone has no verdict. Nested optional-provider failures honored; legacy link-provider requested lists without structured availability are conservatively incomplete, never assumed successful. Profile photo query/fragment stripped.
- Push registration needs separate consent, encrypted hidden token plus dedup hash, no token echo or cross-account transfer; no FCM/APNs delivery. Reports require consent and owned scan metadata references/categories only, remain pending/unverified, no raw content or automatic publication/training. New mobile metadata added to existing reauthenticated account exports, never token values/hashes. Privacy notice version 2026-11-13.5.

### Changed files
`laravel/composer.{json,lock}`; `laravel/config/{mobile,sanctum,legal}.php`; `laravel/database/migrations/2026_11_13_000006_create_mobile_api_tables.php`; `laravel/app/Models/{User,MobileDevice,MobileReport}.php`; `laravel/app/Services/Mobile/{ApiProblem,ApiResponse,GoogleIdToken,MobileAccounts,MobileScans,MobileScanResult,MobileData}.php`; `laravel/app/Services/Web/AccountDataExport.php`; `laravel/app/Http/Requests/MobileScanRequest.php`; `laravel/app/Http/Controllers/Api/V1/MobileController.php`; `laravel/app/Http/Middleware/{MobileApi,MobileToken,ScanQuota}.php`; `laravel/app/Providers/SafetyServiceProvider.php`; `laravel/bootstrap/app.php`; `laravel/routes/{api,console}.php`; `laravel/lang/{ar,en}/{api,legal}.php`; `laravel/tests/Feature/MobileApiV1Test.php`; `laravel/tests/Fixtures/openssl-test.cnf`; `docker-compose.yml` (docs read-only test mount); `docs/{MOBILE_API_V1_DESIGN.md,OPENAPI_V1.json,SECURITY.md,WORK_LOG.md}`; `README.md`; local generated Graphify index. Vendor/cache artifacts updated by normal package installation/discovery, never indexed.

### Tests and operations
- Full SQLite `php vendor/bin/phpunit --exclude-group live-engine --no-progress`: 209 tests / 2730 assertions passed. Final avatar-query stripping, empty-body logout and nested provider-availability additions: MobileApiV1Test 19 tests / 642 assertions passed. Earlier focused PostgreSQL MobileApiV1Test: 18 / 686 passed; full PostgreSQL outcome is recorded below on completion.
- Native test keys generated in RAM (2048-bit RSA), never written or real credentials. A portable public OpenSSL test config fixes Windows missing-host-config generation. Fixtures verify wrong signature/audience/issuer/expiry/email/presenter/algorithm, absent config/key failures, subject linking/collision, suspension/deletion, bearer-only auth, owned expiry/revocation/token cap, all seven service routes, upload validation/consent/refunds, normal-only privacy/coverage, owned reports/history, encrypted push permissions and cascade, metadata-only exports, per-token limits, Amman midnight, media/query/HTTPS errors, OpenAPI route/ref coverage.
- Full disposable PostgreSQL regression completed: 209 tests / 3625 assertions passed (8m59s). Final changed profile/logout/nested-provider cases rechecked afterward: three tests / 53 assertions passed on PostgreSQL. Final OpenAPI nullable-verdict contract explicitly includes null as absence of a verdict, never a fourth risk label; its targeted contract test passed separately.
- Graphify refreshed locally without an LLM and queried successfully for GoogleIdToken/MobileScans/MobileToken. Final index 2582 nodes / 5204 edges, 402 unique source paths; exclusion audit found zero secret/runtime/storage/dependency paths. Windows path-normalization/unsupported-file warnings were non-blocking. No real account tokens, push data or scan inputs indexed.
- Node/browser-unit suite: 16 passed, unchanged JavaScript/assets. Python engine unchanged; engine unittest not rerun for this Laravel-only task. Existing live-engine tests intentionally excluded; real mobile Google IDs and matching non-placeholder engine bridge remain owner configuration blockers, not bypassed by tests.
- Additive migration applied successfully to actual local SQLite. No account deletion/purge or scheduler worker run. Temporary hidden loopback HTTP server: `/api/v1/me` 401 JSON and `/api/v1/openapi.json` 200 JSON, both no-store and nosniff, no provider/user requests; server stopped afterward.

### How to test / limits
Commands/manual flow and configuration are in docs/MOBILE_API_V1_DESIGN.md; client contract docs/OPENAPI_V1.json. Native Android SDK backend ID tokens commonly target a server/web audience; configure that exact audience and any distinct native azp, separately for Android/iOS. IDs are not guessed. APIs require HTTPS outside local/testing. No native app, live Google/paid-provider test, device attestation/nonce/PKCE system, push delivery or mobile-report admin processing is claimed. Different-sub/provider email collisions require separate authenticated linking. Conflicting existing push binding needs owned removal/revocation before rebinding. Normal reports show actual available evidence; unknown provider availability is not success. Native privacy onboarding, account-policy acceptance/deletion/data-rights/expert UI remain website/future native integration, not App Store-ready. Apple 4.8 reviewed: a general Google-login consumer app generally needs an equivalent privacy-preserving login option (commonly Sign in with Apple), subject to specific exceptions; recheck policy and in-app account deletion requirements before release. Existing framework advisories/legal identity deferral remain release blockers. No secrets or scan content in logs/Graphify.

## 2026-11-13 — Safe redirect observations (implemented and verified)

### Summary
- Added separate authenticated `/scan/redirects` GET/POST, linked from the link scanner. Explicit unchecked consent and metadata-only `lookup.redirects` receipt precede dispatch. Suspended users blocked; ten requests/minute, existing CSRF/session/security headers retained. No history, credits/usages, cases, feedback captures, result cache or raw input flash. Privacy notice version 2026-11-13.4 discloses direct destination requests and tracking/cross-border limits.
- New protected engine `/extract/redirects` runs each request in a disposable isolated interpreter with minimal environment, no credentials/proxies/URL argv, bytecode disabled and memory-only stdin/stdout. Parent permits four simultaneous workers per engine process and kills/reaps on a five-second total deadline. No OS sandbox/firewall claim.
- Public DNS validation/pinned numeric socket at every request, original Host/TLS SNI and certificate verification. HTTP:80/HTTPS:443 only, no userinfo, cookies, auth or referer. GET headers only through a 16-KiB unbuffered header reader; tests prove body position stays exactly at header boundary, even with advertised huge/compressed body. Zero application body bytes across the chain, below the requested 64-KiB ceiling. No rendering, execution, HTML/JS/meta-refresh/Refresh-header redirects.
- At most five redirect edges/six observed responses, relative Location resolution, loop/ambiguous/missing/oversized location checks, mixed/private/transition IP prevention, DNS-rebinding protection, rate-limit/network/TLS/header/timeout unavailable reasons. Each observed hop has status/URL/PSL-registered domain; final domain only on a terminal response. No safety verdict. Results escaped text-only/no-store; recognizable query secrets redacted. No result persisted.

### Changed files
`docs/REDIRECT_ANALYSIS_DESIGN.md`; `docs/SECURITY.md`; this log; `README.md`; `engine/core/{redirect_analysis,redirect_worker}.py`; `engine/main.py`; `engine/tests/test_redirect_analysis.py`; `laravel/app/Services/Scan/RedirectAnalysis.php`; `laravel/app/Http/Controllers/RedirectAnalysisController.php`; `laravel/routes/web.php`; `laravel/resources/views/scan/{redirects,link}.blade.php`; `laravel/lang/{ar,en}/{redirects,legal}.php`; `laravel/config/legal.php`; `laravel/public/js/app.js` (optional localized loading text; existing fallback preserved); `laravel/tests/Feature/RedirectAnalysisTest.php`; `laravel/tests/browser/redirect-loading.test.mjs`; generated local Graphify index. No dependencies, migrations, .env or application/engine keys changed.

### Tests
- Focused Python before final rebinding test: 13 passed, including an actual isolated worker rejecting loopback before connecting. Final full Python `.\venv\Scripts\python.exe -m unittest discover -s tests` from engine: 201 tests, one opt-in live RDAP test skipped, zero failures (200 executed). Includes 14 redirect/endpoint tests.
- Full SQLite `php vendor/bin/phpunit --exclude-group live-engine --no-progress`: 191 tests / 2098 assertions passed. New six PHPUnit tests cover auth, consent-before-egress, no raw session/report persistence, unavailable/invalid engine payloads, secret redaction, admin-independent normal-user access, suspended users, RTL, translation coverage, unchecked consent and rate limits.
- Disposable PostgreSQL `docker compose run --rm phpunit php vendor/bin/phpunit --configuration phpunit.pgsql.xml --filter RedirectAnalysisTest --no-progress`: six tests / 94 assertions passed. No production DB used; test services stopped after verification.
- Node `node --test (Get-ChildItem laravel/tests/browser -Filter '*.test.mjs' | ForEach-Object FullName)`: 16 passed, including localized loading/back-navigation recovery. No new precache entry or npm build; existing versioned direct app.js serving retained.
- Final startup-deadline guard added after the full suite: if OS process creation exhausted five seconds, kill/reap without releasing the URL. Focused final Python redirect suite: 15 passed. OS creation/termination scheduling cannot promise real-time wall-clock response; the request budget remains five seconds. No further Laravel/browser code changed after their passing suites.
- Graphify refreshed locally without an LLM, successfully queried for isolated_redirects/RedirectAnalysis/HeaderReader. Final index: 2435 nodes / 4864 edges, 381 unique source paths, zero excluded secret/runtime/storage/dependency paths. Non-blocking Windows normalization and unsupported-file warnings retained honestly. No remote indexing or real user samples used.

### How to test / limitations
See `docs/REDIRECT_ANALYSIS_DESIGN.md` for exact focused/full commands and manual flow. Sign in, open `/scan/redirects`, consent separately and use a harmless test URL. A loopback target must be blocked without connecting; public visits need informed consent because even GET may track or trigger server actions. No public suspicious URL was contacted in tests. End-to-end public web lookup remains blocked by the previously documented placeholder bridge configuration; owner must configure valid matching credentials without weakening guards. No live Google/provider flow or visual browser audit was claimed. Destination observations vary with location/time/User-Agent and prove no safety or identity. HTML/JS redirects and nonstandard ports unsupported; unrecognized secrets cannot be automatically guaranteed redacted. Parent timeout/crash discards partial output. Process isolation is not OS-level sandboxing. Browser/OS/TLS packet buffering and infrastructure/destination logs are outside application no-retention/zero-body-consumption guarantees. A scheduler/account purge was not run.

## 2026-11-13 — Security hardening (implemented; deployment blockers remain)

### Completed
- Checklist and evidence: docs/SECURITY.md; prior design/research note docs/SECURITY_DESIGN.md. No .env, APP_KEY or ENGINE_API_SECRET change. Probed only configuration booleans: engine uses its placeholder; Laravel lacks a non-placeholder bridge credential. Both now fail closed; live scans require owner-managed matching strong credentials. Do not undo that guard to “fix” scan errors.
- Per-route/account/IP scan/OCR/auth limits, admin rate limit and recent same-account verification for provider-key/account-limit edits. Existing role, suspension, quotas and OAuth state checks preserved. Admin validation discards raw rejected/unknown inputs.
- Session payload encryption, HttpOnly/Lax cookies; Secure enforced on HTTPS/production. CSP self-only scripts, constrained avatar/HIBP origins, no objects/base/framing; style-only inline exception preserved. HSTS only on HTTPS, nosniff/no-referrer/framing/permissions headers on normal/error/JSON responses; production debug forced off. All supported HTML/JSON error responses omit exception text/traces. Offline document gets CSP/referrer meta and shell cache version advanced.
- Actual image signatures/dimensions/size validated in PHP plus gateway; arbitrary file scans still accept risky signatures for genuine analysis. Email headers/size validated. Engine ASGI byte caps before multipart parsing, Content-Length-independent checks and 30-second body deadline. OCR upload closes on failure and rejects animated images. Added element limits to QR URL/domain lists; engine validation never echoes raw inputs.
- Public-only DNS-pinned HTTPX transports, original TLS SNI/Host/certificate verification, no environment proxy/implicit redirects. RDAP redirects rechecked, WHOIS connects to pinned public IP, directory health shares stronger transition-range rejection. All provider clients use the secure transport while preserving explicit consent.
- Laravel engine bridge: private destinations only, DNS pinned, no redirects/proxies, validated operation paths, HTTPS required beyond loopback, non-placeholder credential required before dispatch. Google/optional Facebook OAuth fixed-origin egress pinned, redirects disabled before Guzzle redirect middleware; no token-POST retry/TLS/state weakening.
- Engine socket peer guard ignores forwarded-header spoofing; only loopback/RFC1918/ULA accepted, all non-health routes require constant-time non-placeholder secret validation. OpenAPI/docs disabled; launcher binds loopback with access/proxy logs disabled. Direct main launcher rejects public bind. Legacy helper no longer bypasses default credentials.
- Laravel reporting class-only; sensitive HTTPX/httpcore/access logs suppressed. User model serialization hides remember token/provider subject; provider model already hides key. Removed legacy hard-coded phone demo reputation: numbers with no real lookup now remain unknown.
- Corrected Python requirements to match already-installed audited versions; no runtime packages installed. Re-enabled Composer advisory blocking; lock metadata refreshed using --no-install --no-scripts, no dependency version changed. Audit artifacts contain public package/advisory data only.

### Tests / measured outcomes
- Full SQLite PHPUnit: **171 tests / 1901 assertions passed**. Final CSP compatibility/data-rights/security focused run: **33 / 356 passed**.
- Full PostgreSQL PHPUnit before final debug/error/model additions: **168 / 2648 passed**. Targeted SecurityHardeningTest + GoogleProviderTest + AdminAndMessageTest: **34 / 419 passed** on PostgreSQL. Final trusted-versus-spoofed proxy cookie/security run: **16 / 204 passed** on PostgreSQL and **16 / 156** on SQLite. Secure flags are finalized after TrustProxies, not just before it. No live database used.
- Full Python unittest: **181 tests passed, 1 opt-in live RDAP test skipped**. Unhandled engine exceptions are caught before server reporting, with generic unavailable responses and class-only log records; this final regression is included in the full suite.
- Node browser-unit tests: **15 passed**, including offline CSP/no-referrer and cache privacy.
- Real temporary loopback HTTP: Laravel privacy page 200 with CSP/nosniff/no-referrer/HttpOnly cookie, no X-Powered-By, no HSTS on HTTP; engine health 200, unauthenticated internal/status 403 with nosniff. No credentials, cookie values, user scans or external provider calls printed/submitted. No engine was listening on 8000 before smoke checks. Temporary servers (8092/8093) stopped afterward.
- Composer validate passed. Composer audit: **4 unresolved framework advisories** (laravel/framework 11.57.1). Installed Python 39 packages: clean known-advisory audit. Original requirements: 83 advisory entries in two old packages. Corrected declared pins (13 packages): clean; direct-only audit and installed transitive audit documented separately. No clean-production claim.
- Graphify refreshed locally, with final source exclusion audit/query before completion. Docker cleanup removes only AmanLink disposable test services, never unrelated containers. No account purge or production configuration mutation. The CSP form-action allowlist includes only self and accounts.google.com so a POST-initiated Google reauthentication redirect remains usable; [MDN documents browser differences](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/form-action). No inline script exception was added.

### Changed files
New: `docs/{SECURITY.md,SECURITY_DESIGN.md,composer-audit.json,pip-audit.json,pip-audit-requirements.json,pip-audit-requirements-after.json}`; `engine/core/{public_http,request_security}.py`; `engine/tests/test_security.py`; `laravel/app/{Http/Middleware/SecurityHeaders.php,Services/EngineEndpoint.php,Services/PublicDestination.php,Services/Scan/UploadContent.php,Rules/SupportedImage.php,Auth/PublicOAuthTransport.php,Auth/FacebookProvider.php}`; `laravel/lang/{ar,en}/{security,security_errors}.php`; `laravel/tests/Feature/SecurityHardeningTest.php`.
Updated: `engine/{main.py,requirements.txt}`; core registration_lookup/directory_health/screenshot_reader; external apis/gemini_messages/file_reputation/hibp; engine tests credentials/evaluation/master/domain fixtures; `start.ps1`; Laravel bootstrap, routes, session/services config, SafetyServiceProvider/GoogleAuthServiceProvider, GoogleProvider, EngineClient/ScanGateway, Scan/Message/ImagePrivacy/Admin controllers, User hidden fields, admin/account-data/friendly-error views, offline HTML/service worker; composer.json/lock; PHPUnit base synthetic credential fixture, Authentication/AdminAndMessage/GoogleProvider tests; browser legal-public-shell test; README/WORK_LOG and generated graph index.

### Operator follow-up and limits
**Do not publish as security-complete:** replace the placeholder through the approved owner secret workflow and upgrade Laravel to a supported patched release (11 security support ended March 2026). User rules forbid modifying the actual keys/.env, so this task does not configure them. Session-encryption change may invalidate old plaintext sessions once. Configure firewall/egress rules, reverse-proxy/static security headers, production TLS, PHP limits/logs and multi-worker rate limiting. PHP trusted-host DNS uses OS resolver timing. Vendored JS/native runtimes/OS packages and a full browser/penetration/accessibility audit are outside Composer/PyPI coverage. No actual Google/provider session was exercised. Exact commands/checklist: docs/SECURITY.md.

## 2026-11-13 — User data rights (implemented and verified)

### Completed implementation
- `/account/data`: Arabic/English account-data and deletion-confirmation UI, linked from profile and safety settings. `/account/data/download?format=json|csv`: streamed profile, complete history metadata and case metadata, consent receipts and own categorical privacy requests. Lazy batches avoid truncating at the old 10,000-row history cap. No server export file.
- Explicit fixed projections exclude model serialization, provider IDs, remember tokens, credentials, sessions, raw summaries, free-text case titles, raw inputs and encrypted snapshots. Google photo query/fragment removed. CSV headers bilingual and formula-like values escaped. Dates use Asia/Amman, database timestamps UTC.
- Same-account, verified Google identity confirmation through fresh OAuth state; five-minute intent/authorization; session rotation. Wrong identity/state/provider, expiry, cancellation or missing verification leave downloads locked. Existing history CSV, JSON/print and expert case downloads also require this gate. Existing history exports use generic rule-result summaries and case exports omit free-text titles. Existing ownership/expert checks remain.
- `consent_logs`: append-only receipts with type, version, grant/withdrawal and time. Policy acceptance/withdrawal atomic with receipt; withdrawal references the version actually accepted. Provider permission recorded in scan services before dispatch, never with input/hash/URL/email; failure prevents dispatch. Receipt describes permission, not actual provider usage. No invented past receipts.
- Browser password range UI also records consent through a fixed CSRF-protected endpoint before HIBP. Only `{consent:true}` is sent to Laravel, never password/hash/prefix/result. Failed recording prevents the external lookup.
- Existing rights form and authorized admin inbox `/admin/legal` reused. Existing account-delete phrase and checkbox, verified-Google/admin restrictions and 14-day restore window preserved. New bilingual validation discards rejected arbitrary input instead of flashing it.
- Consent receipts survive soft deletion/restoration, cascade on final account purge. No real account deletion/purge performed. New additive migration `2026_11_13_000004_create_consent_logs.php` applied locally. Policy version advanced to 2026-11-13.2 with an appended changelog entry.

### Files
New: `docs/DATA_RIGHTS_DESIGN.md`; consent migration; `laravel/app/Models/ConsentLog.php`; `laravel/app/Services/Web/{ConsentLedger,DataReauthentication,AccountDataExport}.php`; `laravel/app/Http/Controllers/AccountDataController.php`; `laravel/app/Http/Middleware/RequireDataReauthentication.php`; `laravel/resources/views/privacy/account-data.blade.php`; `laravel/resources/views/components/account-rights.blade.php`; `laravel/lang/{ar,en}/rights.php`; `laravel/tests/Feature/DataRightsTest.php`.
Updated: OAuth SocialiteController; LegalDesk; ScanService and Link/File/Sms/Qr/Breach/Email/Message scan services; Safety/Profile/Case controllers; bootstrap middleware aliases; web routes; profile/settings/breach views; password-exposure.mjs and its Node tests; legal/breach translations and legal config; PHPUnit TestCase and existing Profile/MasterFeatures/ReportsAndEvaluation/ExperienceLevel tests to establish explicit recent-verification preconditions and verify safe exports; README and this journal; generated Graphify index.

### Verification
- Full SQLite PHPUnit: 153 tests / 1726 assertions passed before the final bilingual CSV header/cascade test additions. Final focused DataRightsTest: 17 tests / 199 assertions passed, including 10,001 records, OAuth identity/state/expiry, every export gate, secret/raw-field exclusion, CSV formula protection, consent failures/atomicity, password receipt privacy and purge cascade.
- Node browser-unit suite: 14 tests passed, including consent receipt ordering and blocking external lookup on receipt failure.
- Full PostgreSQL suite: 153 tests / 2453 assertions passed. Final focused PostgreSQL DataRightsTest: 17 tests / 250 assertions passed, including the last CSV-header and purge-cascade additions.
- Final combined SQLite DataRightsTest + LegalPagesTest: 28 tests / 407 assertions passed after the final policy wording/header updates.
- Migration applied successfully to the actual local SQLite database. No live user export, account deletion/purge, external provider lookup or Google sign-in was performed; tests use isolated synthetic data and HTTP stubs.
- Graphify refreshed locally and queried for AccountDataExport, DataReauthentication and ConsentLedger. Index exclusion audit passed with zero secret/storage/runtime/dependency source-path violations. Disposable PostgreSQL test containers removed afterward; unrelated containers retained.
- Existing rights-form, admin authorization, account restoration and purge tests remain in the full regression suite. Engine unchanged; Python suite not rerun for this Laravel/browser task.

### How to test / limits
Commands and manual flow: docs/DATA_RIGHTS_DESIGN.md. Google can reuse an existing SSO session; choosing the account is not proof of a fresh password/MFA challenge. No live Google account or real provider was used in tests. Export scope is deliberately metadata-only for history/cases; it does not return raw evidence or all data held by external providers. Old limited history exports remain separate from the complete account export. Rights tickets still require manual substantive handling; changing status is not execution. Direct engine callers outside Laravel do not populate the website consent ledger. No visual screenshot/WCAG certification. Controller identity/public email/legal review remain deferred by the owner.

## 2026-11-13 — Evaluation Lab v2 and consented feedback (implemented and verified)

### Summary
- Added exact UTF-8 CSV `text,url,label,source,kind` with canonical three-verdict labels, strict limits/duplicate rejection, genuine offline SMS/link/combined-message evaluation, one-vs-rest precision/recall/F1 and explicit unavailable/not-applicable counts. Reports separate synthetic/real, scanner and Arabic/English/mixed/undetermined script groups. v1 remains legacy-compatible; no trained-model or real-world accuracy claim.
- Added 126 authored synthetic development samples (120 mapped from the prior corpus, six caution cases) and computed metadata-only report `docs/EVALUATION_V2_SYNTHETIC_REPORT.json`. All 126 are synthetic, zero real samples; script groups are 56 Arabic, 63 English, seven mixed. Known-matrix fixtures test the real partition without claiming real data collection.
- Fresh scan results now offer consented metadata feedback. A separate unchecked opt-in plus source/permission acknowledgment allows encrypted SMS/message/link samples only, expiring for access after 30 Amman calendar days. This narrow latest-user-authorized exception is recorded in AGENTS and privacy policy version 2026-11-13.3. Ordinary scans remain metadata-only; no raw file/email/screenshot/standalone QR retention. Withdrawal, consent receipts, expiry cleanup and user-owned metadata export are covered.
- Recent-reauth protected admin review requires a human label and provenance before private formula-safe CSV export; opinions never become ground truth automatically. Samples never train rules or call providers. Strict report projection strips unexpected raw fields. No dependencies or secrets changed.

### Changed files
`AGENTS.md`; `README.md`; this log; `docs/EVALUATION_LAB_V2_DESIGN.md`; `docs/EVALUATION_V2_SYNTHETIC_REPORT.json`; `engine/core/evaluation_v2.py`; `engine/main.py`; `engine/tests/test_evaluation_v2.py`; `engine/tests/data/{README.md,evaluation_v2_synthetic.csv,evaluation_v2_report_fixture.json}`; `laravel/app/Services/{EvaluationLab,ScanFeedbackService,AccountDataExport}.php`; `laravel/app/Services/Scan/{ScanService,LinkScan,SmsScan,MessageScan}.php`; `laravel/app/Services/Scan/ScanResultData.php`; `laravel/app/Models/ScanFeedback.php`; `laravel/app/Http/Controllers/{EvaluationController,EvaluationLabController,ScanFeedbackController,ScanController,MessageController}.php`; `laravel/database/migrations/2026_11_13_000005_create_scan_feedback.php`; `laravel/config/legal.php`; `laravel/bootstrap/app.php`; `laravel/routes/{web,console}.php`; `laravel/lang/{ar,en}/{eval_lab,legal}.php`; `laravel/resources/views/evaluation/{index,lab-panel,v2,feedback}.blade.php`; `laravel/resources/views/components/scan-feedback.blade.php`; `laravel/resources/views/{scan/result,message/result,profile/index}.blade.php`; `laravel/tests/Feature/EvaluationLabV2Test.php`; refreshed local Graphify output.

### Tests and operations
- Full SQLite `php vendor/bin/phpunit --no-progress`: 196 discovered, 2017 assertions, 11 live-engine tests skipped, no failures (185 executed). Final Arabic report/RTL addition: focused EvaluationLabV2Test 14 tests / 120 assertions passed.
- Full PostgreSQL `docker compose run --rm phpunit php vendor/bin/phpunit --configuration phpunit.pgsql.xml --exclude-group live-engine --no-progress`: 182 tests / 2814 assertions passed before three final additional tests; focused final feedback suite 14 / 157 passed on PostgreSQL. Docker test services stopped afterward. Final translation-only view change rechecked with SQLite.
- Full Python `.\venv\Scripts\python.exe -m unittest discover -s tests` from engine: 187 tests, one opt-in live RDAP test skipped, no failures (186 executed). Includes six new evaluation tests. Existing Node/browser-unit suite: 15 passed. Domain/file result regression: five / 61 passed.
- Actual offline local-rule evaluation produced the 126-sample report without external providers or any real user input. Feedback migration applied successfully to the actual local SQLite application; no account purge or scheduler worker was run.
- Graphify refreshed locally with `graphify update . --no-cluster` (no remote LLM), then successfully queried for EvaluationLab/ScanFeedbackService/evaluate_v2. Graph: 2350 nodes / 4670 edges, 370 unique source paths; exclusion audit found zero indexed secret/runtime/dependency/storage paths. Work log and design notes preserve the reasoning/limits between sessions. Windows path-normalization and unsupported-file notices were non-blocking.

### How to test / known limits
Use `docs/EVALUATION_LAB_V2_DESIGN.md` for exact commands and manual admin/result/review/withdrawal flow. Engine bridge credentials remain placeholder and correctly fail closed; owner configuration is needed before live web scans/evaluations can succeed. Never weaken that guard. This CSV cannot measure binary files, QR images/OCR, header authentication, RDAP or breach accounts; no invented metrics for unsupported scanners. Synthetic co-developed labels are development regression evidence only. Language is a script heuristic, sample-level labels are shared across input modes, and directory changes can affect rules beyond the fingerprint. Real feedback requires human permission/de-identification/label review. Access expires immediately at the deadline; physical removal depends on scheduler/review-page cleanup. Previously downloaded authorized copies cannot be recalled. Split feedback exports exceeding upload limits. No end-to-end live Google/provider or comprehensive visual/accessibility certification. Existing legal identity/contact deferral and framework security blockers remain documented separately.

## 2026-11-13 — Legal and informational pages (implemented and verified)

### Implemented
- Eight public routes: privacy, terms, about, contact, FAQ, report-fraud, how-we-judge, accessibility. Arabic first; explicit English switch; RTL/LTR.
- Legal copy and templates marked TODO-LEGAL-REVIEW, visible draft disclosure, versioned changelog.
- Owner explicitly deferred controller identity, public email, team/university names. They remain null in `laravel/config/legal.php`, with honest unavailable text; no invented details.
- Account-policy acknowledgment records version/time after an unchecked checkbox is explicitly accepted. OAuth state untouched; Google profile collection disclosed before sign-in. Existing scanners retain their separate provider consent; acknowledgment is a non-blocking first-login notice.
- Categorical contact/rights requests, own-account status, restricted admin inbox, manual status handling; no free text, attachments or outbound email. Rejected arbitrary values are cleared before validation can flash them into sessions.
- Operational response target 14 calendar days in Asia/Amman, not claimed as statutory. UTC database timestamps, Amman calculation and presentation. Closed requests eligible for prune after 90 days; account deletion remains its existing separate 14-day restore/purge workflow.
- Shared footer includes all eight links, including standalone friendly errors. Fraud channels come only from existing verified/fresh directory data.
- New migration `2026_11_13_000003_create_legal_requests.php`; no changes to .env, keys, engine or existing business contracts.

### Relevant files
`docs/LEGAL_INFORMATION_DESIGN.md`; `docs/WORK_LOG.md`; `README.md`; `AGENTS.md`; `.graphifyignore`; generated `graphify-out/` local graph/cache; `laravel/config/legal.php`; `laravel/lang/{ar,en}/legal.php`; `laravel/database/migrations/2026_11_13_000003_create_legal_requests.php`; `laravel/app/Services/Web/LegalDesk.php`; `laravel/app/Http/Controllers/LegalController.php`; `laravel/app/Models/LegalRequest.php`; `laravel/app/Models/User.php` (date cast); `laravel/resources/views/legal/{page,inbox}.blade.php`; `laravel/resources/views/components/legal-{consent,footer}.blade.php`; `laravel/resources/views/{layouts/app,home,errors/friendly,admin/index}.blade.php`; `laravel/public/css/app.css`; `laravel/public/{offline.html,service-worker.js}`; `laravel/routes/{web,console}.php`; `laravel/tests/Feature/LegalPagesTest.php`; `laravel/tests/browser/legal-public-shell.test.mjs`.

### Final verification
- Python unittest: 167 tests passed, one opt-in live RDAP check skipped.
- Node browser-unit tests: 13 passed, including two new worker privacy/cache tests.
- SQLite full Laravel suite: 138 tests / 1536 assertions passed after the timezone fix. After the final offline-footer assertion additions, focused LegalPagesTest: 11 tests / 208 assertions passed.
- PostgreSQL full Laravel suite on the final implementation: 138 tests / 2226 assertions passed (6m22s), disposable database only.
- The timezone regression exposed local-time-to-UTC serialization; LegalDesk now converts to UTC after computing calendar periods in Asia/Amman. The boundary test reloads persisted timestamps.
- New additive migration applied successfully to the actual local SQLite application. No account purge was executed.
- Actual local HTTP smoke check: all eight public pages in Arabic and English returned 200, correct RTL/LTR and shared footer (16 requests). No contact request, provider check or user scan content was submitted through the live app. Temporary loopback test server stopped afterward.
- Graphify created/refreshed locally and successfully queried for LegalDesk, LegalController and WORK_LOG. Exclusion audit: 321 source files, zero source paths in excluded secret/storage/dependency/cache/runtime locations. A harmless Graphify Windows path-normalization warning does not prevent indexing; no remote LLM used.

### Testing and limits
Use the exact commands in `docs/LEGAL_INFORMATION_DESIGN.md`. Manual checks: open `/privacy` (Arabic) and `/privacy?lang=en`; sign in to see the unchecked account-policy prompt; submit a categorical request and see its own-account status; an authorized administrator handles it at `/admin/legal`. No automated Google sign-in against a real account was performed; existing auth regression tests stayed green. No screenshot comparison or comprehensive assistive-technology/WCAG audit was performed. These pages use existing direct-served assets, so no npm build or new library is required.

## 2026-11-14 — Language redirection loop fix and analysis service configuration investigation

### Summary
- Diagnosed and fixed language redirection bug: background polling in `public/js/app.js` fetched `/family/alerts` without the `X-Requested-With: XMLHttpRequest` header, causing Laravel's session middleware to overwrite the previous URL with the JSON alert endpoint. Clicking language change previously called `return back()`, redirecting users to the raw JSON response. Fixed by adding the AJAX header in `app.js` and adding URL sanitization in `ExperienceController::language()` to ensure safe redirection.
- Investigated the "Scanning is not configured yet" message: confirmed by design (`EngineClient.php` and `request_security.py`) that the system deliberately fails-closed if `ENGINE_API_SECRET` is the documented placeholder (`changeme-amanlink-secret`) to prevent running with insecure default credentials. The owner must supply matching non-placeholder secrets in `laravel/.env` and `engine/.env` to enable live engine dispatching.

### Changed files
- `laravel/app/Http/Controllers/ExperienceController.php`
- `laravel/public/js/app.js`
- `docs/WORK_LOG.md`

### Tests and indexing
- `php -l laravel/app/Http/Controllers/ExperienceController.php`: passed without syntax errors.
- Refreshed Graphify graph via `graphify update . --no-cluster`.

## 2026-11-14 — Engine bridge secret setup and restart

### Summary
- With the user's explicit authorization, generated a fresh random shared bridge secret and set the same value in `laravel/.env` and `engine/.env`. The value is excluded from logs and this file.
- Stopped the stale engine that still rejected the current secret, then restarted Uvicorn on the default `127.0.0.1:8000` and Laravel on `127.0.0.1:8080` using project configuration. Stopped the temporary 8001/8081 pair after confirming the default ports worked.
- Laravel's `EngineDiagnostics::inspect()` reported `connected: true` against the default engine URL. Engine health and Laravel home both returned HTTP 200.

### Tests and indexing
- `engine/venv/Scripts/python -u -m unittest -v tests.test_engine_credentials`: 4 tests passed.
- Live bridge diagnostic from Laravel against `http://127.0.0.1:8000`: connected; provider availability was reported separately.
- PHPUnit could not run: `php artisan test` is unavailable in this installation, and PHPUnit's runner reported it could not open the existing `vendor/autoload.php` bootstrap file. No Laravel test result is claimed.
- `graphify update . --no-cluster` completed (2,878 nodes / 5,739 edges); `graphify query "Engine bridge shared secret connection diagnostics startup ports"` confirmed the updated work-log entry and engine diagnostic/client symbols are indexed.

### Remaining work and limitations
- Open or refresh `http://localhost:8080` and retry the scan. The older 8000 process was the cause; it loaded the old secret before restart.
- Only engine bridge connectivity was verified. A complete user file scan was not submitted, and provider keys other than VirusTotal remain unavailable according to engine status.
- Changed configuration: `laravel/.env`, `engine/.env`; project record: `docs/WORK_LOG.md`.


## 2026-11-14 — Privacy, scanner semantics, evaluation, audit logging, and compatibility review

### Summary
- Case snapshots and JSON exports now recursively remove raw `url` and `original_url` fields for link cases; the regression test checks nested values, DB persistence, and exported output.
- Email results distinguish claims in message headers from cryptographic verification, state that cryptographic checks are not performed, and explain the limits in Arabic and English in the UI and reports.
- Updated `.gitignore` to track `.env.example` while continuing to ignore real `.env` files. Updated the Laravel and FastAPI example variables and README setup guidance; no `.env`, `APP_KEY`, or engine secret file was changed.
- Added `engine/tools/evaluate_independent.py`, its design note, tests, and an aggregate JSON report. The report measures only the bundled authored synthetic regression set and is labeled as such; no independent field-labeled data was present. Domain and breach lookups remain unscored without external data/consent.
- Added JSON daily security logs with 30-day retention, allowlisted categorical metadata, request UUID propagation from Laravel to FastAPI, and keyed IP fingerprints. Added bilingual privacy disclosure. Raw scan content, URLs, file contents, secrets, and exception messages are excluded.
- Compatibility review found PHP 8.3 and locked Carbon 3 suitable for a future Laravel 13 path; the root constraints still pin Laravel 11 and PHPUnit 10. No framework or dependency update was made. Composer manifest validation passed; a dependency solver check could not run because Composer is absent from the PHP test image and network access was disabled.

### Tests
- Focused privacy PHPUnit: 1 test / 20 assertions passed.
- Focused email Python unittest: 13 passed; focused email PHPUnit: 4 tests / 96 assertions passed.
- Independent evaluator Python unittest: 5 passed.
- Security audit PHPUnit: 2 tests / 24 assertions passed; security audit engine unittest: 1 passed.
- Full Laravel PHPUnit suite, disposable PostgreSQL, with the repository-root Docker and launcher mounts and excluding the opt-in `live-engine` group: 240 tests / 4,075 assertions passed.
- Full engine suite: `python -B -m unittest discover -s tests -v` — 221 passed, 2 opt-in integrations skipped. `python -m pytest` could not run because pytest is not installed; unittest is the repository-required runner.
- Browser JS suite: 23 passed. `composer validate --no-check-publish --no-interaction` passed.
- The first full PHPUnit launch lacked the repository-root Docker mount and reported one setup error; rerunning with the correct mounts passed all 240 tests. An intermediate diagnostic command that bypassed the container entrypoint was discarded because it omitted Laravel's temporary-directory setup.
- `graphify update . --no-cluster` completed. Follow-up queries found the new `SecurityAudit`, `RequestCorrelation`, and independent evaluation design/tool/test symbols. Graphify reported 9 fail-closed nodes retained from one unclassified file; a graph-source check found no `.env`, database, storage, log, or virtual-environment source nodes. The retained file was not identified from the current graph report.

### Changed paths and remaining limits
- Privacy and email: `laravel/app/Services/CaseReports.php`, `laravel/app/Services/EmailScanPrivacy.php`, `laravel/app/Services/Scan/ScanRecorder.php`, `laravel/resources/views/components/{email-analysis,experience-result}.blade.php`, `laravel/lang/{ar,en}/email.php`, and corresponding feature tests; `engine/core/{email_auth,email_dns,email_scanner}.py` and email tests.
- Setup and evaluation: `.gitignore`, `README.md`, `laravel/.env.example`, `engine/.env.example`, `engine/tools/evaluate_independent.py`, `engine/tests/test_independent_evaluation.py`, `docs/INDEPENDENT_EVALUATION_DESIGN.md`, and `docs/INDEPENDENT_EVALUATION_SYNTHETIC_REPORT.json`.
- Audit logging: `laravel/config/logging.php`, `laravel/app/Http/Middleware/RequestCorrelation.php`, `laravel/app/Services/SecurityAudit.php`, exception/scan/admin/auth controllers, `engine/core/request_security.py`, `engine/tests/test_security.py`, bilingual privacy language, and `docs/SECURITY_AUDIT_LOGGING_DESIGN.md`.
- Synthetic benchmark results are not independent accuracy claims. Live engine/provider integration tests and live RDAP/OCR tests were not run; provider calls require explicit consent. Laravel 13 dependency resolution and post-upgrade regression testing remain future work.

## 2026-11-14 — Verification and proof audit

### Verification results
- The requested local `php artisan test` command exits with `Command "test" is not defined.` The complete Laravel suite was run using the available PHPUnit runner inside the disposable PostgreSQL container with repository-root Docker and launcher mounts: 240 tests, 4,075 assertions, 0 failures/errors.
- The requested `pytest -q` executable is not installed/available, and `python -m pytest -q` reports `No module named pytest`. Ran the repository-required engine suite instead: `python -B -m unittest discover -s tests -v` — 221 tests passed, 2 opt-in tests skipped, 0 failures/errors.
- Browser suite: 23 tests passed, 0 failed. Evaluator regression suite: 5 tests passed after adding accuracy and macro precision/recall fields.
- Ran the PHPUnit `live-engine` group with `AMANLINK_LIVE_ENGINE=0`: 11 skipped, 0 assertions, 0 failures. The group requires an explicitly enabled local engine and can make real lookup requests.
- `php artisan oauth:check` reports Google credentials are present but provider validation is unknown. The configured app origin and OAuth callback origin differ; the current exact callback is still localhost. The Google Console callback and a real sign-in round trip need manual confirmation. Facebook credentials are absent.
- Laravel upgrade remains a manual dependency change: the app is locked to Laravel 11 / PHPUnit 10; Laravel 13 requires a coordinated framework and PHPUnit upgrade. No dependency files or environment secrets were altered.

### Evaluator output
- Re-ran `python -B -m tools.evaluate_independent --bundled-synthetic --output ../docs/INDEPENDENT_EVALUATION_SYNTHETIC_REPORT.json`; it evaluated 378 authored synthetic rows, emitted no raw samples, and reported `authored_synthetic_regression_only` provenance.
- Latest synthetic aggregate scores (rows/columns ordered `potential_threat`, `use_caution`, `no_warning`): SMS accuracy 0.753968253968254, macro P/R/F1 0.588827838827839 / 0.527777777777778 / 0.556444991789819, CM `[[51,3,6],[0,0,6],[1,15,44]]`, median/p95 45.385/102.929 ms; link accuracy 0.235294117647059, macro P/R/F1 0.133333333333333 / 0.5 / 0.140350877192982, CM `[[0,2,11],[0,0,0],[0,0,4]]`, median/p95 0.067/41.195 ms (17/126 scored); message accuracy 0.753968253968254, macro P/R/F1 0.588827838827839 / 0.527777777777778 / 0.556444991789819, CM `[[51,3,6],[0,0,6],[1,15,44]]`, median/p95 45.849/91.008 ms.
- File, QR and email have no labeled samples. Domain and breach remain unscored because their evaluation requires external lookup. These figures are synthetic regression metrics, not independent field performance.

### Proof locations
- URL privacy code: `laravel/app/Services/CaseReports.php::capture()` calls recursive `withoutRawUrls()` before snapshot redaction, serialization, encryption, and later persistence. Test: `ReportsAndEvaluationTest::test_link_case_snapshots_and_exports_store_metadata_without_raw_urls` verifies direct/nested keys, database storage, and report export.
- Email semantics tests: `EmailScannerTest::test_pass_fixture_extracts_headers_alignment_and_local_link` verifies untrusted header claims and `not_performed` cryptographic verification in both languages; `test_missing_headers_do_not_invent_authentication_or_dns_policy` verifies absence/inconclusive behavior. Laravel view/report tests are in `EmailAnalysisTest`.
- `graphify update . --no-cluster` and a focused query verified the current code and test symbols; no private environment or runtime data was added to the graph.


## 2026-11-14 — Graduation report preliminary pages and Chapter 1

### Completed
- Drafted preliminary pages and Chapter 1 of the AmanLink graduation report in docs/AmanLink_Graduation_Project_Report_Preliminary_and_Chapter_1.docx.
- Report scope and implementation claims were grounded in README.md, docs/WORK_LOG.md, and the project design/evaluation notes. The title is “AmanLink: A Privacy-Preserving Bilingual Platform for Rule-Based Phishing and Social-Engineering Risk Analysis.”
- Included an English abstract and Arabic translation, cover and declaration/authorization templates, contents/list pages, abbreviations, problem statement, objectives, significance, scope and limitations, ethics, methodology overview, report organization, and IEEE-style citations.
- Explicitly identifies the system as rule-based, treats outputs as guidance, distinguishes synthetic regression data from field performance, and does not claim cryptographic email authentication or real OAuth callback validation.
- Added a DOCX builder and six structural tests under docs/.

### Verification
- python -B -m unittest discover -s docs -p test_report_structure.py -v — 6 tests passed.
- Checked DOCX page geometry (3.5 cm left, 2.5 cm other margins), Times New Roman 12 pt body, 1.5 line spacing, abstract lengths, expected Chapter 1 sections, citations, and limitations.
- Tried the required packaged render_docx.py renderer; it could not find soffice.exe because LibreOffice is not installed. Microsoft Word exists but could not be launched through this environment. Visual page-by-page layout QA is therefore not completed; update the TOC field in Word and inspect the document before final university submission.

### Remaining
- Fill in the student name/ID, degree/programme, supervisor, and academic year.
- Confirm the final report template and any faculty-specific formatting requirements with the supervisor; the public university material located during this task identifies graduation-project documentation guidelines but does not expose a complete thesis-format template.
- Chapter 2 and later chapters are intentionally not drafted pending the user's review of this installment.

## 2026-11-14 — Complete graduation report draft

### Completed
- Produced `docs/AmanLink_Graduation_Project_Report_COMPLETE_DRAFT.docx` with preliminary pages, five chapters, IEEE-style references, appendices, screenshots, three architecture/threat/sequence diagrams, a metric chart, and evidence/test registers. The body follows Times New Roman 12 pt, 1.5 spacing, and the requested margins.
- Kept the report aligned to Zarqa University, Jordan, based on the earlier project context. Student/supervisor/year fields remain explicit placeholders pending the student's details.
- Replaced first-installment future-tense text and removed its obsolete end marker. Added traceable citations for the evaluation and security inventory and accessed dates for web documentation.
- Embedded real, sanitized project UI captures as interface evidence. Captions and the report distinguish visual UI evidence from behavioral proof; scanner and OAuth claims remain limited to recorded tests and known gaps.
- Reported the 378-case authored synthetic regression evaluation as synthetic only. Per-scanner coverage limitations, small link support, missing file/QR/email labels, and offline domain/breach checks are disclosed.

### Verification
- `python -B -m unittest discover -s docs -p test_complete_report.py -v` — 8 tests passed. Checks chapter/front matter presence, abstract lengths, typography/margins, 10 embedded images, at least 15 tables, Mermaid text, complete IEEE citation coverage, exact synthetic metric provenance, disclosed open gaps, absence of key material, and absence of partial-draft markers.
- Re-ran the packaged `render_docx.py` against the final file. Rendering is blocked because `soffice.exe` (LibreOffice) is absent from PATH; therefore page-by-page visual inspection and exact pagination could not be verified in this environment.
- Existing full software-suite results and current risk findings are recorded in the 2026-11-14 verification/proof audit above; those full suites were not rerun during document assembly.
- Refreshed Graphify after this entry with `graphify update . --no-cluster` and queried the report builder and completed-report tests. The query returned report-related nodes; Graphify reported retained fail-closed nodes, as recorded in the earlier audit.

### Changed paths and remaining limits
- Added `docs/build_complete_report.py`, `docs/test_complete_report.py`, and `docs/AmanLink_Graduation_Project_Report_COMPLETE_DRAFT.docx`; updated this work log.
- Exact page count and visual layout must be checked by opening the DOCX in Word and updating the contents/list fields. Confirm the university's current thesis template with the supervisor; the public course plan identifies documentation guidance but is not a complete formatting manual.
- Fill in student name/ID, degree/programme, supervisor, and academic year. Resolve the already disclosed Laravel framework advisory records and verify the live Google OAuth callback/round trip before claiming deployment readiness.

## 2026-11-14 — Supervisor scope alignment and age-inclusive usability

### Completed
- Confirmed the supervisor's target users are older adults and people with less digital confidence. Existing caregiver-guided setup, up-to-200% text sizing, simpler result presentation, optional speech, and bilingual RTL/LTR presentation are now described in the complete report as implemented features, not as demonstrated usability outcomes.
- Added academic references for WCAG 2.2 and phishing susceptibility research, accessibility functional requirements, and an ethics-approved user study as a prioritized future evaluation. The report explicitly states that no older-adult participant study, screen-reader validation, or formal WCAG conformance audit has been completed.
- Added an explicit report note that the archived screenshots do not show caregiver setup or large-text settings. It calls for actual application captures before demonstrating those pathways and uses no mock screenshots.
- Added limited, version-free technology hints to the existing separately consented HTTP redirect observation. Hints come only from allowlisted `Server` / `X-Powered-By` values; no response body, added request, normal-scan technology inference, vulnerability claim, or verdict is introduced. Arabic/English consent and limitation copy was updated.
- The user confirmed that no specific InfoHunter source was found and asked to drop it. No integration with an unidentified product is claimed; the report records this boundary.

### Verification
- Complete report builder: packaged Codex Python `docs/build_complete_report.py` — generated the full draft and Chapter 1 draft.
- Complete report suite: packaged Codex Python `python -B -m unittest discover -s docs -p test_complete_report.py -v` — 10 tests passed, 0 failures. Includes reference coverage, 150–250-word abstracts, content for the supervisor's target audience, screenshot disclosure, technology-hint limits, existing metrics and no-secret checks.
- Engine focused checks: `engine/venv/Scripts/python.exe -B -m unittest tests.test_redirect_analysis.RedirectAnalysisTest.test_technology_headers_are_unverified_allowlisted_hints_only tests.test_redirect_analysis.RedirectAnalysisTest.test_unbuffered_headers_stop_before_any_large_or_compressed_body -v` — 2 passed.
- PHP syntax: `php -l` on `RedirectAnalysis.php`, `RedirectAnalysisTest.php`, and Arabic/English redirect language files — no syntax errors.
- The full redirect Python suite reached its async FastAPI endpoint test, where Windows Python 3.14 hung creating the asyncio self-pipe socket (`socket.accept` in `_fallback_socketpair`). The hung test was interrupted. This environment limitation is not a passing suite result.
- Laravel PHPUnit could not start because `laravel/vendor/autoload.php` is absent. Docker is installed but its daemon is unavailable (`permission denied` connecting to Docker Desktop's Linux engine), so the containerized alternative could not run.
- `graphify update . --no-cluster` refreshed 16 changed files; a focused technology query and a separate caregiver/accessibility query returned the changed feature and tests in the local graph. Graphify retained 9 fail-closed nodes from one file outside its current scan corpus; no private environment or runtime data was indexed.

### Changed paths and remaining limits
- `engine/core/redirect_analysis.py`, `engine/tests/test_redirect_analysis.py`, `laravel/app/Services/Scan/RedirectAnalysis.php`, `laravel/resources/views/scan/redirects.blade.php`, `laravel/lang/{ar,en}/redirects.php`, `laravel/tests/Feature/RedirectAnalysisTest.php`, `laravel/config/legal.php`, `laravel/lang/{ar,en}/legal.php`.
- `docs/TECHNOLOGY_HINTS_DESIGN.md`, `docs/REDIRECT_ANALYSIS_DESIGN.md`, `docs/build_complete_report.py`, `docs/build_graduation_report.py`, `docs/test_complete_report.py`, `docs/AmanLink_Graduation_Project_Report_COMPLETE_DRAFT.docx`, `docs/AmanLink_Graduation_Project_Report_Preliminary_and_Chapter_1.docx`, `README.md`, and this log.
- Still required before claiming accessibility effectiveness: actual caregiver/large-text screenshots, an ethics-approved study with intended users, task and comprehension measures, and assistive-technology checks. Still required for Laravel integration confidence: install/restore project dependencies in a working PHP test environment and run PHPUnit. Page-by-page DOCX visual inspection remains unavailable because LibreOffice is absent; verify layout and refresh Word fields on the target machine.

## 2026-11-14 — Synthetic graduation demonstration kit

### Completed
- Added a bilingual demo kit with benign-content and suspicious-pattern URLs, English/Arabic SMS, generated benign and suspicious-domain QR PNGs, an inert benign PDF and the same PDF bytes under a suspicious double-extension name, synthetic `.eml` pairs, and exact plain-text copies for paste-based email analysis.
- All URL/mail domains use reserved example namespaces. No destination is contacted, no provider lookup is enabled, and no executable/macro/malware payload is included. The suspicious file is an inert PDF; only its filename intentionally triggers code-capable/double-extension rules. The suspicious QR reports caution because it shows a brand-like subdomain and unusual port; the evidence is not represented as proof.
- Added a generator that invokes the current local scanner modules and writes a metadata-only measured outcomes manifest (12 outcomes), plus a ZIP for direct use in the defense. `docs/demo-kit/` is excluded from Graphify so sample contents are never indexed.
- Explicitly documented that AmanLink detects phishing/social-engineering indicators and does not test for SQL injection, XSS, or general web application vulnerabilities. No live vulnerable website is included or represented as detected.

### Verification
- `engine/venv/Scripts/python.exe -B -m py_compile docs/generate_demo_kit.py engine/tests/test_demo_kit.py` — passed.
- `engine/venv/Scripts/python.exe -B docs/generate_demo_kit.py` — generated the assets and computed 12 current scanner outcomes; created `docs/AmanLink_Demo_Kit.zip`.
- From `engine/`: `venv/Scripts/python.exe -B -m unittest tests.test_demo_kit -v` — 6 tests passed, including actual QR decode/scan, bilingual SMS, link rules, email claim-vs-crypto semantics, inert PDF/double-extension behavior, metadata-only manifest, and ZIP contents.
- External lookups were disabled in generated outcomes; QR scan tests assert no actions and no provider calls.

### Changed paths and remaining limits
- Added `docs/DEMO_KIT_DESIGN.md`, `docs/generate_demo_kit.py`, `docs/demo-kit/**`, `docs/AmanLink_Demo_Kit.zip`, and `engine/tests/test_demo_kit.py`; updated `.graphifyignore` and this log.
- The “suspicious” samples are deterministic synthetic patterns. They do not establish a live domain's reputation, real user susceptibility, message authenticity, malware behavior, or web-app vulnerability. The email scanner correctly treats uploaded authentication headers as untrusted claims; it does not cryptographically verify the messages.

## 2026-11-14 — External API dependency clarification

### Completed
- Reviewed the local scanner modules, provider wrappers, consent plumbing, and domain/email/breach flows to clarify what works without third-party services for the project defense.
- Recorded the architecture distinction: Laravel-to-FastAPI is the project's own internal service API; VirusTotal, Google Safe Browsing, Gemini, HIBP, and DNS/RDAP lookups are external services or data sources.
- Confirmed local URL/SMS/QR/file/email analysis remains the baseline. Reputation, breach history, current DNS/registration, and optional Gemini enrichment rely on remote data; when unavailable/declined, checks must remain unavailable/inconclusive rather than fabricate a result.

### Verification
- Read-only source inspection of `engine/core/*_scanner.py`, `engine/external/*`, `engine/main.py`, and Laravel scan service consent plumbing. No code changed; no test suite was run for this explanatory task.
- Refreshed Graphify and queried provider/local scanner boundaries.

### Changed paths and remaining limits
- Updated only this work log. Remote data completeness remains bounded by provider/registry coverage, consent, network access, and provider availability. Email cryptographic DKIM verification is not implemented.

## 2026-11-15 — Front-end design corrections (RTL, colour, reading order)

### Completed
- Design-only pass requested by the owner: fix colour, right-to-left, top-to-bottom ordering and related UI errors **without touching the back end**. No controller, service, model, migration, route, config, `.env`, engine module, or database content was changed.
- `laravel/public/css/app.css`: fixed three invisible-text contrast defects (light feature chip, active mint panel index, active filter pill), differentiated nested cards, replaced the dark-print/black-ink rule with a light-paper print override, added RTL mirroring for directional arrows and decorative artwork, isolated Latin data, and added a shared `.legacy-page` / `.result-workspace` layout system with `order` rules that keep the page heading above notices.
- Fifteen legacy toolkit pages now share that frame. Removed every forced `dir="rtl"` on content, bilingualised Arabic-only subtitles and English-only meta badges, and isolated URL/domain/email/password/QR-domain fields as LTR. `safety/report.blade.php` had its notice before its `<h1>`; the heading was moved first in the DOM and pinned with CSS `order`.
- `smart/result.blade.php` was rebuilt on the existing `.result-workspace` pattern: it previously showed the *opposite* language in its verdict subtitle with an inverted `dir` expression, rendered empty icon spans, duplicated the recommended-action block, and closed a `<div>` that had been opened as a section.
- Fixed empty conditional icon blocks (`scan/history`, `cases/index`), four invisible `tel:` links plus the directory source link, three dead `onchange` handlers pointing at non-existent IDs, a duplicate file-picker `onclick`, three `__(__(...))` double wrappers, single-language copy in `incident-guide`, `safety/settings`, `safety/report` options and `qr-comparison`, the `theme-color` mismatch in `errors/friendly.blade.php`, and the duplicated "AmanLink · AmanLink" default title.
- Added `docs/UI_DESIGN_FIXES.md` (research basis, assumptions, limits) and `laravel/tests/Feature/UiDesignTest.php` (9 tests covering source, stylesheet, and rendered HTML in both locales).

### Verification
- `php artisan view:cache` — all 78 Blade templates compiled successfully (an initial inline `@hasSection/@else/@endif` title expression failed Blade compilation with HTTP 500; corrected to `@yield('title','AmanLink')@hasSection('title') … @endif` and recompiled).
- `php vendor/bin/phpunit tests/Feature/UiDesignTest.php` — 9 passed, 475 assertions.
- `php vendor/bin/phpunit` — 263 tests, 3,607 assertions, 0 failures, 11 skipped (the opt-in `live-engine` group; the Python engine was not started for this front-end task).
- `php artisan view:cache` + live HTTP smoke test against `php artisan serve` on 127.0.0.1:8080: `/`, `/directory`, `/call`, `/privacy?lang=ar|en`, `/about`, `/faq`, `/accessibility` all returned 200 with one stylesheet link and correct `dir="rtl"`/`dir="ltr"`; Arabic and English subtitles render per locale.
- CSS brace balance checked: 426 opening / 426 closing braces.

### Changed paths and remaining limits
- `laravel/public/css/app.css`; 30+ files under `laravel/resources/views/` (layout, errors, 15 legacy pages, `smart/result`, `scan/domain`, `home`, `scan/index`, and components: incident-guide, incident-checklist, qr-comparison); `laravel/tests/Feature/UiDesignTest.php`; `docs/UI_DESIGN_FIXES.md`; this log.
- No browser screenshot comparison, automated contrast measurement, or screen-reader/older-browser verification was performed. The 15 legacy-skeleton pages were restructured; other pages were checked for the specific defects above but not comprehensively redesigned. Verdict wording, evidence content, scan behaviour and consent flows are unchanged; the dark palette was preserved rather than replaced with a light theme.

### Graphify refresh
- `graphify update . --no-cluster` — rebuilt the local graph (2,971 nodes / 6,089 edges), re-extracting 30 changed files. `graphify query "UiDesignTest UI design corrections"` returned the new design note and all 9 `UiDesignTest` methods, confirming the changed feature is indexed.
- Honest indexing limits: Graphify skipped 21 files with no supported extension/shebang, including `laravel/public/css/app.css` (CSS is not a classified code type here), and reported 5 Blade fragments with no extractable symbols. The stylesheet is therefore covered by the PHPUnit assertion tests and `view:cache`, not by graph nodes. No remote/LLM indexing service was used; existing `.graphifyignore` exclusions for `.env`, databases, storage, logs, vendor trees and uploads were retained.

## 2026-11-15 — Arabic graduation defense report for five members

### Summary and paths

- Prepared `docs/AmanLink_Graduation_Defense_Report_AR.docx` for Zarqa University, Faculty of Information Technology, Department of Cybersecurity. The editable report has an Arabic body and English abstract, a five-member cover, a 20-minute suggested schedule, five chapters in speaking order, section-level speaker labels, proposed scripts and transitions, demo cues, and committee questions.
- Used the current local working tree, README, design notes, synthetic evaluator report, repository work log, and the university and relevant standards publishers' official pages. Covered the November 15 interface changes and current verification alongside universal scanning, mobile API reuse, bounded redirect observation, email claims and DNS context, metadata-only retention, restricted feedback, and the intended users' accessibility needs. Synthetic results and field-validation gaps are disclosed.
- Added editable build source `docs/AMANLINK_DEFENSE_REPORT_AR.md`, builder `docs/build_defense_report_ar.py`, and five structure/accuracy tests in `docs/test_defense_report_ar.py`. No application or engine behavior was changed.

### Verification and remaining work

- From the root, bundled `python -B docs/build_defense_report_ar.py` generated the DOCX. `python -B -m unittest discover -s docs -p 'test*_report*.py' -v` passed all 21 tests, including the five new defense-report checks.
- From `laravel/`, `php vendor/bin/phpunit tests/Feature/UiDesignTest.php --no-progress` passed 11 tests and 500 assertions. `php -d sys_temp_dir=<writable QA directory> vendor/bin/phpunit --no-progress --do-not-cache-result` completed with 265 tests, 3,631 assertions, 11 opt-in `live-engine` skips and no failures. The first full run used a restricted default temp location and produced temporary-file errors; the rerun with a writable directory resolved them.
- From `engine/`, `venv/Scripts/python.exe -B -m unittest tests.test_demo_kit tests.test_independent_evaluation -v` passed all 11 tests using the project's Python environment. The attempted bundled interpreter could not load the installed native Pydantic module. The full engine suite and live external providers were not rerun for this documentation task.
- From the root, `node --test` on all `laravel/tests/browser/*.test.mjs` files passed all 25 tests.
- The bundled DOCX rendering script could not find `soffice.exe`. Used installed Microsoft Word to paginate and export the DOCX and bundled Poppler to inspect the page images. The Word rendering showed an alignment issue in Arabic paragraphs and split the digits from `Member` labels. Corrected both in the builder and added regression assertions.
- Re-exported the corrected DOCX with Word and reviewed the 15 page images. Verified the five speaker labels, RTL Arabic and LTR English, all page numbers, and text within the page margins. All 21 report tests passed again.
- Replace the editable names, university IDs, supervisor, and academic year/semester before submission. The 20-minute schedule is a proposed rehearsal duration. Human-subject validation, formal accessibility testing, real provider checks, and public-deployment verification remain open.

### Graphify

- Queried the existing graph for the universal scan, audit, evaluator and UI tests before drafting. Ran `graphify update . --no-cluster` and queried the defense report. Found `docs/build_defense_report_ar.py` and `DefenseReportTests` in the local graph. The refresh uses local code extraction, so Word content and new Markdown semantics are outside this indexing pass.


## 2026-11-15 — AmanLink interface redesign

### Completed
- Replaced the homepage layout and copy with a focused introduction, an explicitly labeled teaching example about a time-pressure delivery text, and short descriptions of the supported checks. The example contains no live link or scan result.
- Reworked the official directory into responsive cards drawn from published records. Each card presents contact details, source links, review date and a categorical correction form. Name/type/country filtering and pagination remain available.
- Reorganized the account around identity, scan allowance, and direct links to saved reports, Family Circle, scam practice and personal data. Rebuilt saved report lists and details, family and data pages, scam practice, safety navigation and reading settings. Preserved check routes, fields, consent and access checks.
- Localized all six practice questions and their explanations in Arabic and English. Restored the repository’s licensed self-hosted IBM Plex fonts and replaced the dark visual palette in the shared stylesheet with a warm light palette and green actions.
- Design rationale and limits are recorded in `docs/AMANLINK_INTERFACE_REDESIGN.md`.

### Changed paths
- `laravel/resources/views/`: home, layouts/app, directory/index, profile/index, cases/index and cases/show, family/index, privacy/account-data, safety/index, safety/game, safety/settings, scan/index, components/account-rights, components/legal-footer, components/directory-copy, errors/friendly.
- `laravel/public/`: css/app.css, js/app.js, js/safety.js, favicon.svg, manifest.webmanifest, service-worker.js and the restored fonts.
- `laravel/lang/{ar,en}/{interface,practice}.php`, `laravel/app/Services/SafetyLearning.php`, `laravel/app/Http/Controllers/SafetyController.php`.
- `laravel/tests/Feature/{UiDesign,Authentication,OfficialDirectory,ProductPass}Test.php` and `laravel/tests/browser/legal-public-shell.test.mjs`.

### Verification
- `php artisan view:cache` compiled the Blade views. `php vendor/bin/phpunit` passed 254 of 265 tests with 3,633 assertions using isolated temporary application storage. The 11 opt-in live-engine tests were skipped because the engine was not started for this interface pass.
- `node --test laravel/tests/browser/*.test.mjs` passed all 25 tests.
- Verified the real Laravel pages in Edge at desktop and phone widths down to 320 px, using a separate in-memory SQLite database and fictional directory entries for browser QA. Checked the language switch, menu/Escape keyboard behavior, directory layout and correction form, and text size preview. Captured English and Arabic home screenshots and checked for horizontal overflow and uncaught JavaScript errors.
- `git diff --check` reported no whitespace errors.

### Remaining limits
- The layout rebuild covered the public homepage and the reviewed account, directory, report, family, safety and scan workspace screens. Other screens share the new CSS foundations. Screen-reader and older-browser audits were outside this run.
- The directory only lists reviewed published entries. The three-card layout was exercised with isolated fixtures. No records were published as part of the redesign.
- The reading size control previews the selected value and keeps the previous preferences flow. A site-wide font scaling audit was outside this run.

### Graphify
- `graphify update . --no-cluster` refreshed the local code graph. A query for the redesign returned the design note, the `SafetyLearning` service, the Arabic practice translation file and the new rendered directory and practice tests. The code extractor skips CSS and font assets and does not expose individual keys for the data-only PHP translation files. No external indexing was used.

## 2026-11-15 — Technical cybersecurity defense revision

### Summary and changed files

- Revised `docs/AmanLink_Graduation_Defense_Report_AR.docx` and `docs/AMANLINK_DEFENSE_REPORT_AR.md` to add 17 technical questions and answer cues across all five members. The topics include confidentiality, integrity and availability, trust boundaries, authentication and authorization, sessions, OAuth and Google token verification, CSRF, XSS defenses, SSRF, evidence coverage, phishing indicators, SPF/DKIM/DMARC, static file inspection, QR interpretation, encryption, key handling, data retention, and the difference between regression evidence and field accuracy.
- Cross-checked claims in the current code and installed dependencies. Distinguished app-level AES-256-CBC and HMAC-SHA-256, SHA-256 file/token hashing, RS256 signature verification, and HTTPS transport. The report limits encryption claims to fields and artifacts the application actually protects. It records the absence of local user password checks, the unverified uploaded email header boundary, and the deployment controls still needed. Added primary links for the cryptographic and transport background.
- Updated pagination in `docs/build_defense_report_ar.py` and added a technical-content regression test in `docs/test_defense_report_ar.py`. No application code, secret, or user data changed.

### Verification and remaining limits

- `python -B docs/build_defense_report_ar.py` rebuilt the Word document. Bundled `python -B -m unittest discover -s docs -p 'test*_report*.py' -v` passed all 22 tests.
- From `laravel/`, `php -d sys_temp_dir=<writable QA directory> vendor/bin/phpunit --filter 'SecurityHardeningTest|SecurityAuditTest|EvaluationLabV2Test|MobileApiV1Test|RedirectAnalysisTest|EmailAnalysisTest' --no-progress --do-not-cache-result` passed all 62 tests and 1,112 assertions.
- From `engine/`, `venv/Scripts/python.exe -B -m unittest tests.test_security tests.test_email_scanner tests.test_redirect_analysis -v` passed all 48 tests using the project's Windows Python environment. No live OAuth, third-party reputation checks, penetration testing, or field-accuracy study took place in this documentation task.
- The technical questions are rehearsal material and identify the supporting control, purpose, coverage and open limit for the committee. The existing 20-minute speaking plan remains a suggested duration, with technical questions reserved for rehearsal and committee discussion. The editable cover still needs the members' names and university IDs and the supervisor and term details.
- Microsoft Word rendered 21 pages. Reviewed the page images and verified page numbers, speaker sequence, and the positions of all 17 technical questions.
- `graphify update . --no-cluster` completed and a focused query returned `DefenseReportTests.test_security_questions_are_distributed_across_all_five_members`. The graph uses local code extraction and does not semantically index the report prose.


## 2026-11-15 — Site-wide interface audit and repair

### Completed
- Replaced framework pagination on directory, scan history, profile, cases, family, evaluation and administrative lists with one localized control group. Arrow SVGs have intrinsic dimensions and follow page direction. Existing paginators still generate the filtered URLs and profile history fragment.
- Rebuilt the public legal template with a linked contents panel, named provider policies, document headings and separate request controls. The ordinary language switch has one control. The withdrawal form submits an explicit required confirmation. Directory contact cards group their cited sources inside a disclosure.
- Replaced the remaining legacy scan, message, call and report frames. Scan inputs, real evidence and opt-in fields keep their existing handlers. Native file inputs work under the existing script policy and the workspace search matches visible tool names. Link redirect hints appear with their own hop.
- Updated utility and result views for guided setup, phone reports, voice, image privacy, exports, saved reports, evaluation, moderation and administration. Removed hard-coded call/report contacts in favor of the reviewed directory and fraud guidance. Local phone results present actual local counts and unavailable external reputation.
- Applied saved reading size preferences across the site, translated the affected runtime feedback, and revised small-screen wrapping for larger type and administration form metadata.

### Changed paths
- `laravel/resources/views/`: shared layout, legal, directory, scan, message, smart, profile result, cases, safety, fraud, image privacy, evaluation and administrative pages, including `pagination/links.blade.php`, icon sizing and responsive evidence tables.
- `laravel/public/css/app.css`, `laravel/public/js/{app,safety}.js`, `laravel/lang/{ar,en}/interface.php`, and translated safety feedback in `laravel/app/Http/Controllers/SafetyController.php`.
- `laravel/tests/Feature/{InterfaceAudit,UiDesign}Test.php`, `laravel/tests/Integration/LiveEngineTest.php`, and `docs/INTERFACE_AUDIT_DESIGN.md`.

### Verification
- `php artisan view:cache` compiled the Blade views. `php vendor/bin/phpunit --no-progress --do-not-cache-result` completed with 269 tests, 4,167 assertions and 11 opt-in live-engine skips. After the final call wizard and dashboard copy corrections, the focused five-suite Laravel rerun passed 39 tests and 1,259 assertions.
- `node --test laravel/tests/browser/*.test.mjs` passed all 25 tests.
- `InterfaceAuditTest` rendered 45 distinct public, member and administrative paths in both locales (90 page render cases). Regression assertions cover single-group profile pagination with preserved filters, policy anchor destinations and withdrawal confirmation.
- Edge inspected 21 paths in both locales at 320 px, checked 200% text at the same width on profile, scan workspace and privacy, and checked desktop and mobile previews. The final browser pass had no document overflow or uncaught JavaScript errors. It verified the call wizard and caregiver step counters, policy contents disclosure and anchor, workspace search, and bounded profile pagination icons with isolated SQLite fixtures.
- `git diff --check` passed.

### Remaining limits
- Render and browser checks use isolated SQLite fixtures. Live provider checks, Google OAuth, hardware capture and independent screen-reader audits require their own environment and were outside this pass.
- CSS is verified by assertions and the browser. Graphify may skip CSS and other files without extractable symbols.

### Graphify
- Ran `graphify update . --no-cluster` locally (3,112 nodes and 6,274 edges). The follow-up query found the interface audit, pagination template, profile and privacy regression tests, and design note. Stylesheets and some data-only templates have no extractable symbols.

## 2026-11-15 — Interaction polish for directory, calls and uploads

### Completed
- Compacted the official directory cards. Website reporting channels use a short action label and a full-address copy button. Published sources are deduplicated per card. Phone and email channels retain direct actions.
- Rebuilt the call assessment around active question cards, four progress stages, validation feedback, keyboard focus, and a review of the selected answers. The native form remains available for browsers without JavaScript.
- Grouped safety tools by purpose, explained the scope of reviewed phone-number reports, and made the fraud report form show the reference field only for link or phone reports when enhanced.
- Shared the upload field across scanner inputs, screenshots, images, and evaluation files. It uses a native chooser, drag-and-drop, a filename and removal control, and client-side feedback where applicable. Combined scanning keeps its existing confirmation and file handling, now with its actual filename target. Screenshot removal and replacement cancel pending extraction and clean up preview URLs.
- Introduced consistent form spacing and focus states, and used “Message check” / “فحص الرسائل” for the message entry.

### Changed paths
- `laravel/resources/views/{directory,message,fraud,safety,scan,smart,privacy,evaluation}/`, `layouts/app.blade.php`, and the shared `file-picker`, `directory-copy`, `smart-entry`, and `icon` components.
- `laravel/public/css/app.css`, `laravel/public/js/{app,upload,call}.js`, `laravel/lang/{ar,en}/interaction.php`, and directory presentation in `DirectoryController.php` and `DirectoryCatalog.php`.
- `laravel/tests/Feature/{InterfaceInteraction,UiDesign,LocalAntiFraud}Test.php`, `laravel/tests/browser/file-upload.test.mjs`, and `docs/INTERFACE_INTERACTION_DESIGN.md`.

### Verification
- `php artisan view:cache` compiled the Blade views. `php vendor/bin/phpunit --no-progress --do-not-cache-result` completed with 273 tests, 4,240 assertions, 11 opt-in live-engine skips, and no failures.
- `node --test laravel/tests/browser/*.test.mjs` passed 28 tests, including new native input, file validation and combined-flow cases.
- Edge rendered 11 routes in both locales at 320 px. Verified the four-stage assessment and review, the exact reporting URL supplied to copy, report fields by category, the native file chooser, drop onto the native input, invalid file feedback, combined scan drop, and screenshot preview/removal. The four focused Arabic pages also reflowed at 200% text size on 320 px. The final browser runs had no uncaught JavaScript errors.
- `git diff --check` passed.

### Limits
- The Edge run used isolated fixtures. Clipboard verification captured the full value sent to the browser clipboard API without overwriting the system clipboard. Live directory destinations, OCR results, and third-party scanner responses were outside this interaction pass.
- The upload area uses browser file capabilities and retains native selection as the fallback. Server-side file limits and consent remain authoritative.

### Graphify
- `graphify update . --no-cluster` refreshed the local graph (3,137 nodes and 6,314 edges). A focused query located the file picker, directory source grouping, and the new Laravel and browser regression tests. CSS and markup-only components are limited by the extractor’s symbol coverage.

## 2026-11-15 — Scan result clarity and account preferences

### Completed
- Aligned the text and upload panels in “Scan everything,” grouped review controls, and restored the missing detection evidence container. The browser flow now completes local scans without using duplicated or unsupported warnings.
- Collapsed situation-specific response steps and expert tools in the result views. Preserved prominently displayed checked evidence and the recommended action. Replaced simultaneous playback controls with a single stateful action using local voices. The fraud guidance opens immediately when the user explicitly reports lost money.
- Showed public domain registration fields and source in both experience modes. A retrieved registration is neutral context. An unsuccessful request displays the lookup reason and any returned delay. File results present static inspection and optional hash reputation separately, with observed fingerprint/size, format or signature limitations, and provider reason when available.
- Removed caregiver setup from the interface, redirected its old URL, and gave reading settings a 100% text-size reset that preserves the other choices. Profile history has summary search and ordering shared by CSV, and the daily allowance meter displays the remaining amount.

### Changed files
- Scan projection and engine: `laravel/app/Services/Web/ScanPresentation.php`, `laravel/app/Services/Scan/{ScanRecorder,UniversalPresentation}.php`, `engine/core/file_scanner.py`.
- Interface: `laravel/resources/views/components/{domain-registration,experience-result,file-coverage,fraud-advice,smart-entry,speech-control}.blade.php`, `laravel/resources/views/smart/{index,result}.blade.php`, `laravel/resources/views/layouts/app.blade.php`, `laravel/resources/views/profile/index.blade.php`, `laravel/resources/views/safety/{index,settings,caregiver}.blade.php` (caregiver removed), `laravel/public/css/app.css`, `laravel/public/js/{fraud-speech.mjs,safety.js,universal.js}`, and the Arabic and English `domain.php`, `experience.php`, and `file.php` translations.
- Account: `laravel/app/Http/Controllers/{ProfileController,SafetyController}.php`. Design: `docs/RESULTS_AND_PREFERENCES_DESIGN.md`.
- Tests: Laravel `DomainRegistrationTest`, `FileInspectionTest`, `InterfaceAuditTest`, `MasterFeaturesTest`, `ProfileTest`, `UiDesignTest`, `LiveEngineTest`; browser `fraud-speech.test.mjs` and `universal-scan.test.mjs`; engine `test_file_inspection.py`.

### Verification and limits
- `php artisan view:cache` passed. The full `php vendor/bin/phpunit --no-progress --do-not-cache-result` run completed with 276 tests, 4,273 assertions and 12 opt-in live-engine skips. The targeted live test `test_local_link_file_and_email_results_report_observed_coverage` passed with 21 assertions through the real Laravel and FastAPI bridge. It checked `https://example.com`, a signature-recognized PNG, text without a supported signature, and an inert EML file. No reputation or DNS provider was contacted.
- The focused Laravel rerun passed 69 tests and 1,679 assertions. `node --test laravel/tests/browser/*.test.mjs` passed 29 tests. From `engine/`, `venv/Scripts/python.exe -B -m unittest discover -s tests -p test_file_inspection.py -v` passed 13 tests.
- Edge checked 320 px reflow in Arabic and English on the smart scan, profile, and reading settings. It also confirmed desktop input/attachment alignment and completed an Arabic two-stage smart link scan against the real engine, with no uncaught JS exceptions.
- RDAP was verified with a recorded public registry fixture and an isolated rate-limit response. Native audio depends on a browser-installed local voice. Files with unrecognized signatures, encrypted contents or unsupported internals may have incomplete inspection. The other 11 optional live-engine scenarios were outside this run.
- A final FileInspectionTest/ProfileTest rerun passed 16 tests and 163 assertions. `git diff --check` passed.

### Graphify
- `graphify update . --no-cluster` refreshed the local graph (3,180 nodes and 6,375 edges). The follow-up query located the registration and file-coverage projection, combined-scan presentation, playback controller, and profile filters. Markup-only and translation files have limited AST coverage.

## 2026-11-15 — Family Circle, live alerts, and administration

### Completed
- Moved the safety inbox above Family Circle invitations and relationships. Reorganized invitation consent, pending dates and actions, incoming/outgoing relationship cards, unread states, and older alert navigation.
- Added a persistent header bell and a dismissible, accessible notice for new unread alerts. A visible tab checks every three seconds and again on return. Background/closed tabs pause. An existing notification appears through the unread badge and inbox. The header request receives only IDs and unread state, and the inbox response is scoped to the signed-in recipient and projected to consented alert metadata.
- Rebuilt the administrator landing page with direct navigation to metrics and engine diagnostics, reviews, charts and accessible tables, integrations, account limits, and activity. Integration cards receive status only. Replaced the account menu caret glyph with a centered SVG.

### Changed files
- Backend: `laravel/app/Http/Controllers/{FamilyController,AdminController}.php`, `laravel/app/Models/User.php`, `laravel/app/Services/FamilyAlerts.php`, `laravel/app/Notifications/FamilyThreatDetected.php`.
- Interface: `laravel/resources/views/{family/index,admin/index,layouts/app}.blade.php`, `laravel/resources/views/components/{family-alert-row,family-connection,icon,threat-dashboard}.blade.php`, `laravel/public/css/app.css`, `laravel/public/js/{app,family-alerts}.js`. Arabic and English translations in `laravel/lang/{ar,en}/{admin,family}.php`.
- Tests: `laravel/tests/Feature/{PhaseTwoTest,AdminAndMessageTest}.php` and `laravel/tests/browser/family-alerts.test.mjs`. Design: `docs/FAMILY_INBOX_AND_ADMIN_DESIGN.md`.

### Verification and limits
- `php artisan view:cache` passed. `php vendor/bin/phpunit --no-progress --do-not-cache-result` completed with 277 tests, 4,316 assertions, and no failures. The 12 separate opt-in live-engine cases were skipped in that suite. `node --test laravel/tests/browser/*.test.mjs` passed 31 tests. `git diff --check` passed.
- An isolated Edge run used two fixture accounts and the actual local FastAPI engine. It created and accepted an invitation, submitted an inert file with a disguised extension, saw the bell count and notice on the recipient’s open directory page, followed the notice into the Arabic inbox, and marked the alert as read. The notice appeared approximately 4.8 seconds after starting the sender-side request sequence, including the scan. No external provider was used.
- Edge verified Family Circle and Administration reflow at 320 px in Arabic and English at 100% and 200%, the desktop caret center, and the Arabic administration overview and integrations. A final desktop pass confirmed that the integrations shortcut scrolls to the section and its cards align in two columns. No uncaught browser JavaScript errors.
- Alerts stay inside AmanLink. Closing the site or leaving the tab in the background pauses live updates. The next signed-in visit or return to the tab checks for unread alerts. Delivery timing depends on the next successful request. The test used isolated data, with no production rollout or user notifications.
- The final Family Circle, Administration, and interface audit rerun passed 25 tests and 699 assertions.

### Graphify
- `graphify update . --no-cluster` refreshed the local graph (3,220 nodes and 6,436 edges). The follow-up query found the recipient inbox, polling/rendering functions, account eligibility check, and the administration integration view projection. Blade and translation files have limited AST coverage.

## 2026-11-16 — Publish project to GitHub

### Summary
- Added the GitHub remote and pushed the current `fix/full-product-pass` branch. GitHub reports commit `fc47e3b75e9b536f03f0415af556b83dae57d617` at that branch.
- Added ignore rules for local `.agents/` configuration and temporary Office lock files. Existing `.env` files, local databases, logs, dependency trees, and Graphify output remain excluded; `.env.example` templates remain publishable.

### Changed files
- `.gitignore`
- The previously pending project changes included in commit `fc47e3b` (244 files across the Laravel app, engine, docs, and tests); this work-log update was committed as `21d63c4`.
- `docs/WORK_LOG.md`

### How to test
- No application test suite was run for this Git publication task.
- Push verification: `git ls-remote origin HEAD refs/heads/fix/full-product-pass refs/heads/main` returned commit `fc47e3b` for `HEAD` and `fix/full-product-pass`.
- Repository status confirmed the local branch tracks `origin/fix/full-product-pass`.
- `graphify update . --no-cluster` completed; the post-log refresh re-extracted the updated work log and rebuilt the graph to 3,225 nodes / 6,440 edges. A query returned the new GitHub publication entry.

### Known limitations
- The changes are on `fix/full-product-pass`; the repository's default branch was not changed.
- Graphify did not rebuild because it detected no changed code files. Its attempt to refresh the globally installed skill was denied by filesystem permissions, but graph refresh and query completed.

## 2026-11-16 — Image privacy upload and metadata inspection

### Summary
- Raised image privacy inspection and cleaning to 15 MiB across the picker, Laravel, bridge, multipart middleware, and FastAPI. Windows startup passes the bundled 16 MiB file and 18 MiB request settings to the Artisan child process. Image-specific validation and upload errors are available in Arabic and English.
- Displayed readable EXIF, nested EXIF and GPS, dates, camera and serial fields, PNG text and modification time, XMP packets, supported JPEG IPTC and other recognized container fields. Missing common fields show an empty status. The response distinguishes unreadable fields, opaque binary metadata, and values above the display budget. The tool displays metadata only in the current no-store response and does not add an entry to scan history or send the image externally.

### Changed files
- Engine code: `engine/core/{image_metadata,image_privacy,qr_decode,request_security}.py` and `engine/main.py`.
- Laravel code: `app/Http/Controllers/ImagePrivacyController.php`, `app/Rules/SupportedImage.php`, `app/Services/Scan/{ScanGateway,UploadContent}.php`, `resources/views/{layouts/app,privacy/image}.blade.php`, `public/css/app.css`, and `lang/{ar,en}/image_privacy.php` within `laravel/`.
- Tests: `engine/tests/test_image_privacy.py`, `laravel/tests/Feature/{ImagePrivacyTest,InterfaceInteractionTest}.php`, and `laravel/tests/Integration/LiveEngineTest.php`.
- Setup and documentation: `start.ps1`, `README.md`, `MASTER_IMPLEMENTATION.md`, `docs/IMAGE_PRIVACY_METADATA_DESIGN.md`, and this log.

### How to test
- From `laravel/`, `php -d sys_temp_dir=<writable temp directory> vendor/bin/phpunit --no-progress --do-not-cache-result` completed with 281 tests, 4,371 assertions, and 12 opt-in live-engine skips. The focused `tests/Feature/ImagePrivacyTest.php` run passed 4 tests and 55 assertions.
- From `engine/`, `venv/Scripts/python.exe -B -m unittest discover -s tests -v` completed with 233 tests and two opt-in RDAP/OCR skips. Real multipart tests accepted exactly 15 MiB for both actions and rejected 15 MiB plus one byte.
- Using an isolated local FastAPI process, ran `AMANLINK_LIVE_ENGINE=1` with `php -d sys_temp_dir=<writable temp directory> vendor/bin/phpunit tests/Integration/LiveEngineTest.php --filter test_camera_payload_image_scrub_and_phone_lookup_use_the_real_engine --no-progress --do-not-cache-result`. It passed one test and 21 assertions, including inspecting a 15 MiB PNG and downloading it with its test comment removed. The 11 other live test cases were not run in this focused pass.
- An isolated `artisan serve --no-reload` HTTP check confirmed that PHP accepted a 15 MiB multipart body before CSRF validation (419 from the intentional missing token) and returned 413 for an 18 MiB file plus multipart overhead. `node --test laravel/tests/browser/*.test.mjs` passed 31 tests. `git diff --check` passed.

### Known limitations
- Supports still JPEG, PNG and WebP up to 20 MP. Cleaned PNG output is capped at 16 MiB. Metadata already stripped by another app cannot be recovered. Proprietary or unsupported encodings can remain opaque, and the table reports when the 512 KiB display budget is exceeded. The original photos behind the submitted error screenshots were unavailable, so verification used synthetic images.
- Existing Laravel and engine processes need to be restarted to apply the updated code and PHP settings. Custom reverse proxies must permit multipart overhead above the application limit.

### Graphify
- `graphify update . --no-cluster` refreshed the local graph to 3,282 nodes and 6,573 edges. A focused query found `ImagePrivacyController`, `inspect_metadata`, `ImagePrivacyTest`, and `ImagePrivacyUploadTest`. The source audit found 494 unique paths and zero excluded paths. The extractor reported a Windows path-normalization warning and no symbols for the new translation arrays and shared layout. No remote or LLM extraction was used.

## 2026-11-16 — Image privacy accepts 100 MiB and 100 MP

### Summary
- Raised the independent file-size and decoded-pixel limits for the image privacy tool to 100 MiB and 100 megapixels. The picker, translated messages, PHP multipart limits, Laravel validation and bridge, and engine enforce the updated limits. The engine allows a longer image upload and reads the request-scoped file directly.
- Bounded PNG encoding at the existing 16 MiB cleaned-download limit. PNG timestamp inspection seeks past large chunks. Other image tools continue to use their existing limits.

### Changed files
- `docker/php/conf.d/99-amanlink.ini`, `engine/{main.py,core/image_privacy.py,core/image_metadata.py,core/request_security.py}`, `laravel/app/Services/Scan/{UploadContent,ImageScan}.php`, and `laravel/lang/{ar,en}/image_privacy.php`.
- `engine/tests/test_image_privacy.py`, `laravel/tests/Feature/{ImagePrivacyTest,InterfaceInteractionTest,ProductPassTest}.php`, and `laravel/tests/Integration/LiveEngineTest.php`.
- `README.md`, `MASTER_IMPLEMENTATION.md`, `docs/IMAGE_PRIVACY_METADATA_DESIGN.md`, and this log.

### Tests
- From `laravel/`, `php -d sys_temp_dir=<writable temp directory> vendor/bin/phpunit --no-progress --do-not-cache-result` completed with 282 tests, 4,378 assertions, and 12 opt-in live-engine skips. The separate `AMANLINK_LIVE_ENGINE=1` run filtering `test_camera_payload_image_scrub_and_phone_lookup_use_the_real_engine` passed one test and 23 assertions with a real 100 MiB PNG. The other 11 opt-in live cases were outside this focused run.
- From `engine/`, `venv/Scripts/python.exe -B -m unittest discover -s tests -q` completed with 236 tests and two opt-in RDAP and OCR skips. Degenerate and over-limit images were rejected, a real 100 MP image was inspected, and both multipart actions accepted exactly 100 MiB and rejected one byte over. The old engine deadline caused timeouts during the first multipart test run, and the updated image-specific timeout passed the suite.
- `node --test laravel/tests/browser/*.test.mjs` passed all 31 tests. `git diff --check` passed. PHP reported 101 MiB per upload and 102 MiB per multipart request through the bundled ini scan directory.
- An isolated Windows `artisan serve --no-reload` HTTP probe received all 104,857,911 bytes of the multipart request (100 MiB file plus headers) in about 105 seconds and returned the expected 419 for the intentionally missing CSRF token. The earlier 35-second client deadline was insufficient for the development server. The separate live Laravel bridge test verified the metadata result and clean download.

### Known limitations
- Supports still JPEG, PNG and WebP. The independent 16 MiB limit applies to the cleaned PNG download. Large or high-resolution images can require substantial decoding memory. Pillow emits a pixel-count warning near 100 MP with its default configuration; the app rejects images over the explicit 100 MP limit before loading pixels.
- Restart any running PHP and engine processes. Deployments behind a proxy must also allow the entire multipart request.

### Graphify
- `graphify update . --no-cluster` refreshed the local code graph. A focused query found `CleanPngBuffer`, `UploadContent`, `ImagePrivacyUploadTest` and the resolution-boundary test. The source audit found 494 paths and zero exclusion violations. The extractor reports the existing Windows normalization warning and has limited coverage of translation arrays and configuration files.

## 2026-11-16 — Live PHP upload ceiling and startup recovery

### Summary
- The serving PHP process on `127.0.0.1:8080`, also used by the active tunnel, reported a 2 MiB per-file and 8 MiB per-request limit. That process rejected a 3 MiB image before Laravel and FastAPI could read it. The earlier integration check used a separately configured PHP instance.
- The normal `php artisan serve` command passes the bundled upload directives directly to the PHP child. The Windows launcher checks the actual serving process on the existing `/up` endpoint and restarts a verified repository web process if its PHP limits are insufficient. Unrelated listeners are not stopped. PHP upload errors now report the actual server file limit when it is below the app limit. Runtime readiness details are limited to direct loopback health checks.
- Restarted the actual PHP listener on port 8080 and confirmed the new process applies `101M` per file and `102M` per request, leaving the 100 MiB application limit in place. The local FastAPI engine and tunnel stayed running. A second launch reused both existing processes.

### Changed files
- `start.ps1`, `laravel/app/Console/Commands/ServeAmanLink.php`, `laravel/app/Providers/SafetyServiceProvider.php`, `laravel/bootstrap/app.php`, `laravel/app/Http/Middleware/LocalUploadReadiness.php`, `laravel/app/Services/Scan/ImageUploadRuntime.php`, `laravel/app/Http/Controllers/ImagePrivacyController.php`, and `laravel/lang/{ar,en}/image_privacy.php`.
- `laravel/tests/Feature/{ImagePrivacyTest,ProductPassTest}.php`, `README.md`, `docs/IMAGE_PRIVACY_METADATA_DESIGN.md`, and this log.

### How to test
- From `laravel/`, `php -d upload_max_filesize=2M -d post_max_size=8M -d sys_temp_dir=<writable temp directory> vendor/bin/phpunit --filter 'ImagePrivacyTest|ProductPassTest' --no-progress --do-not-cache-result` passed 19 tests and 195 assertions. `php -d sys_temp_dir=<writable temp directory> vendor/bin/phpunit --no-progress --do-not-cache-result` completed with 285 tests, 4,401 assertions and 12 opt-in live-engine skips.
- A real authenticated HTTP regression with an isolated SQLite account and CSRF token rejected a synthetic 3 MiB PNG on the legacy PHP configuration and reported the exact 2 MiB ceiling. The same file displayed embedded metadata and returned a clean PNG via the updated Artisan server and active FastAPI engine. Invalid image bytes were rejected, the page remained available, the result was no-store, and forwarded health requests did not receive the local readiness header. A plain `artisan serve` test set the correct child limits without `PHP_INI_SCAN_DIR` or `--no-reload`.
- With `AMANLINK_LIVE_ENGINE=1` and `ENGINE_URL=http://127.0.0.1:8000`, `php -d sys_temp_dir=<writable temp directory> vendor/bin/phpunit tests/Integration/LiveEngineTest.php --filter test_camera_payload_image_scrub_and_phone_lookup_use_the_real_engine --no-progress --do-not-cache-result` passed one test and 23 assertions with a 100 MiB image and the actual running engine. The remaining 11 opt-in live cases were outside this focused run.
- From `engine/`, `venv/Scripts/python.exe -B -m unittest tests.test_image_privacy.ImagePrivacyMetadataTest tests.test_security -q` passed all 22 tests. `node --test laravel/tests/browser/*.test.mjs` passed all 31 tests. PHP lint, PowerShell parse, and `git diff --check` passed.
- On the repaired installation, reload the image privacy page and submit the same image. The local operator can confirm both PHP limits with `curl.exe -s -o NUL -D - http://127.0.0.1:8080/up` and the `X-AmanLink-Image-Upload` response header.

### Known limitations
- The original photo was not available. The 3 MiB reproduction used a genuine synthetic PNG and exercised the real HTTP/PHP parsing, sign-in, CSRF, Laravel route and engine. Public proxy upload limits and network conditions were outside the local verification. The checks cover the image pipeline and the relevant safeguards rather than an exhaustive security audit of the application.

### Graphify
- `graphify update . --no-cluster` refreshed the local code graph. The follow-up query found the replacement Artisan command, runtime upload service, loopback middleware and launcher restart function. The source audit found 497 paths and zero exclusion violations. Graphify reported the existing Windows path normalization warning and limited coverage of the two translation arrays.

## 2026-11-16 — Demo Kit image privacy sample

### Summary
- Added a synthetic 800 × 500 JPEG to `docs/demo-kit/image-privacy/metadata-demo.jpg` and packaged the same file in the Demo Kit ZIP. The JPEG carries camera make and model, capture time and timezone, synthetic GPS with altitude and UTC time, and a comment. The EXIF lens serial number is intentionally empty.
- Added bilingual demo steps and tests for the measured metadata, empty field, cleaned PNG and exact ZIP contents.

### Changed files
- `.graphifyignore`, `docs/DEMO_KIT_DESIGN.md`, `docs/generate_demo_kit.py`, `docs/demo-kit/README.md`, `docs/demo-kit/image-privacy/metadata-demo.jpg`, `docs/AmanLink_Demo_Kit.zip`, `engine/tests/test_demo_kit.py`, and this log.

### How to test
- `engine/venv/Scripts/python.exe -B docs/generate_demo_kit.py` regenerated the archive and fixture successfully.
- From `engine/`, `venv/Scripts/python.exe -B -m unittest tests.test_demo_kit tests.test_image_privacy.ImagePrivacyMetadataTest -v` passed all 14 tests. The real local inspector read the bundled JPEG values, and the cleaned PNG had no EXIF or comment. `git diff --check` passed.
- Upload the original JPEG under **Image privacy → Inspect metadata** to show the fields in the interface. Use the clean-download action and inspect the resulting PNG to demonstrate their removal.

### Known limitations
- The metadata are synthetic. The 21,437-byte file demonstrates inspection and cleaning. Large-upload coverage belongs to the separate image privacy upload tests.

### Graphify
- `graphify update . --no-cluster` refreshed the local graph. A query found the inspection regression and `graphify explain metadata_demo_jpeg` located the generator. The index audit found zero demo asset paths.

## 2026-11-16 — Photo privacy result layout and expert export

### Summary
- Redesigned the photo result using the site's palette and typography. The heading shows the uploaded filename with detected format and dimensions. The overview pairs an in-browser preview with compact camera, lens, file and capture details. Saved coordinates appear in a separate location card.
- The OpenStreetMap embed is scoped to image privacy CSP and receives coordinates only when the user presses the explicitly labeled sharing button. Preview bytes use a browser object URL and are released on reset or page leave. The server does not retain preview files or exports.
- Normal mode receives the overview and location. The saved expert mode adds a technical file section, searchable collapsible tag groups and a JSON attachment. Expert access is checked again on the upload/export action. The client displays a server-rendered result fragment and does not receive technical groups in normal mode.

### Changed files
- `laravel/app/Http/Controllers/ImagePrivacyController.php`, `laravel/app/Http/Middleware/SecurityHeaders.php`, `laravel/app/Services/Web/ImagePrivacyPresentation.php`, `laravel/lang/{ar,en}/image_privacy.php`, and `laravel/resources/views/privacy/{image,image-result,image-technical}.blade.php`.
- `laravel/public/css/app.css`, `laravel/public/js/image-privacy.js`, `laravel/tests/Feature/ImagePrivacyTest.php`, `laravel/tests/Integration/LiveEngineTest.php`, `laravel/tests/browser/image-privacy.test.mjs`, `docs/IMAGE_PRIVACY_METADATA_DESIGN.md`, and this log.

### How to test
- From `laravel/`, `php -d sys_temp_dir=<writable temp directory> vendor/bin/phpunit --no-progress --do-not-cache-result` passed 287 cases with 4,445 assertions and 12 opt-in skips. The first run crossed a real-time boundary in the unrelated data reauthentication test. The rerun passed with no test changes to that area. The focused `--filter 'ImagePrivacyTest|InterfaceInteractionTest|SecurityHardeningTest'` run passed 28 tests and 326 assertions.
- With `AMANLINK_LIVE_ENGINE=1` and the running local engine, `php -d sys_temp_dir=<writable temp directory> vendor/bin/phpunit tests/Integration/LiveEngineTest.php --filter test_camera_payload_image_scrub_and_phone_lookup_use_the_real_engine --no-progress --do-not-cache-result` passed one test with 23 assertions. Eleven other opt-in tests were outside this pass.
- `node --test laravel/tests/browser/*.test.mjs` passed all 32 checks. `node --check laravel/public/js/image-privacy.js` and `git diff --check` passed.
- Edge verified the real authenticated tool using the bundled `metadata-demo.jpg` and isolated accounts at English desktop width (1440 px) and Arabic phone width (390 px). The test covered the actual local engine, original filename and blob preview, the camera and GPS rows, grouped search, expert JSON attachment, ordinary PNG download, consent before any map request, reset, and a viewport without horizontal page overflow. The OpenStreetMap response was simulated in the browser test so no coordinates left the test session.

### Known limitations
- The inline preview, tag search and embedded map use browser JavaScript. The native form supports inspection with summary and technical groups according to experience mode. Reselect the image if a full navigation cleared the file input. Map display depends on OpenStreetMap after consent and is available within its map latitude range.

### Graphify
- `graphify update . --no-cluster` refreshed the local graph. The follow-up query found `ImagePrivacyPresentation`, the controller, and the expert gate regression. The source audit found 502 source paths and zero exclusion violations. Graphify reported its existing Windows path warning and limited coverage of styles and markup-only files.

## 2026-11-17 — Bilingual AmanLink showcase poster

### Summary
- Created a print-ready, Arabic/English A3 portrait project poster inspired by the supplied showcase layout. It introduces six AmanLink capabilities, depicts the Laravel and FastAPI scan flow, explains verdict and check status, and summarizes consent and metadata-only scan history.

### Changed files
- `output/pdf/AmanLink_Project_Poster.pdf` and this log. The PNG delivery preview is outside the repository.

### How to test
- `pdfinfo output/pdf/AmanLink_Project_Poster.pdf` confirmed one upright, tagged A3 page. Rendered the PDF with `pdftoppm -f 1 -l 1 -scale-to 1650 -singlefile -png` and visually checked Arabic shaping, legibility and spacing.
- A local Python `unittest` pass using pypdf passed all four checks for page dimensions, bilingual text, embedded glyphs, and absence of source-poster credits or links. Chromium verified loaded fonts, RTL markup and zero overflow in the content panels. No scanner or application code was edited, so app test suites were outside this artifact check.

### Known limitations
- The poster has a selected feature list and project branding. Team, supervisor, institutional marks and public demo links were omitted because their details were unavailable for this poster. Physical printing was not tested. Some PDF text extractors require Unicode normalization for Arabic presentation forms.

### Graphify
- `graphify update . --no-cluster` updated the local graph to 3,376 nodes and 6,747 edges. A follow-up query found this work-log entry and the scan services described in the poster. The graph audit found 502 source paths and zero excluded paths. The CLI skipped PDF text extraction because its own environment lacks pypdf. The poster PDF is outside the code index. No remote or LLM indexing ran.

## 2026-11-17 — Poster supervision and engineering team

### Summary
- Added bilingual academic supervision and development credits, the cybersecurity department, and five engineering team cards to the same A3 poster. Four vector QR codes and clickable PDF links use the supplied LinkedIn destinations. The fifth card displays an initials mark.

### Changed files
- `output/pdf/AmanLink_Project_Poster.pdf`, `.graphifyignore` and this log. The PDF is explicitly excluded from Graphify to keep supplied names and profile destinations out of the index. The PNG preview was refreshed outside the repository.

### How to test
- `pdfinfo output/pdf/AmanLink_Project_Poster.pdf` confirmed one tagged A3 portrait page. Chromium reported all fonts loaded and zero layout overflow, and the full-page preview was inspected at 1,650 pixels.
- Local Python `unittest` checks passed 3 PDF checks using pypdf and 1 OpenCV QR check using the 300 dpi `pdftoppm` print raster. The four clickable destinations and the four decoded QR destinations matched the supplied URLs exactly. No application code changed, so application test suites were outside this artifact check.

### Known limitations
- Latin spellings were inferred from supplied profile URL slugs and transliterated where no slug was available. One member has an initials tile since no profile URL was supplied. Physical printing and LinkedIn account access were not tested.

### Graphify
- `graphify update . --no-cluster` rebuilt the local graph with 3,382 nodes and 6,753 edges. The follow-up query found this log entry. The audit found 502 source paths, no excluded source paths, no poster nodes and no supplied LinkedIn URLs. The extractor reported its existing Windows path-normalization warning.

## 2026-11-17 — Gemini free-tier setup review

### Summary
- Verified the existing Gemini setup at `/admin#admin-integrations` and the opt-in test path at `/message`. Administrators can save an encrypted provider key through the dashboard. The engine sends up to the first 2,000 message characters to Google when the user opts in.
- Checked [Google pricing](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.5-flash-lite), [model deprecations](https://ai.google.dev/gemini-api/docs/deprecations#gemini-2.5-flash-models), and [unpaid-service terms](https://ai.google.dev/gemini-api/terms#unpaid-services). The adapter targets `gemini-2.5-flash`, for which Google limits new access and announces automatic redirection on December 1, 2026. A fresh free-tier setup should use and validate a supported model, such as `gemini-3.5-flash-lite`.

### Changed files
- This work log and the refreshed local Graphify index.

### How to test
- In `engine/`, `.\venv\Scripts\python.exe -B -m unittest tests.test_message_rules.ArabicMessageRulesTest.test_arabic_normalization_preserves_exact_original_spans tests.test_message_rules.ArabicMessageRulesTest.test_jordanian_secrets_and_bilingual_scenarios` passed two local message-rule tests.
- Running `tests.test_message_rules.OptionalGeminiMessageTest` and `tests.test_sms_explainability.SMSExplainabilityTest` with `unittest` stopped at Windows asyncio loopback socket initialization. `php vendor/bin/phpunit --filter AdminAndMessageTest` stopped because PHPUnit could not read `vendor/autoload.php` in this session.

### Known limitations
- Live Gemini calls were outside this review. Test with a synthetic message containing no personal, sensitive, or confidential data. Leave the free integration disabled for real messages carrying such data until the outbound payload and consent flow are reviewed. Local scanning is available when Gemini is declined, disabled, or inconclusive.

## 2026-11-17 — Free model alternatives for message analysis

### Summary
- Compared [local Ollama with Qwen 3.5 4B](https://ollama.com/library/qwen3.5:4b), [GroqCloud Free](https://console.groq.com/docs/rate-limits), and [Cloudflare Workers AI Free](https://developers.cloudflare.com/workers-ai/platform/pricing/). Local inference is the suggested starting point for a demo with private messages. Hosted inference requires explicit consent and remains subject to provider quotas and data handling.
- Confirmed that [Gemini 3.5 Flash-Lite](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.5-flash-lite) still has a documented free tier, while the existing AmanLink adapter targets the deprecated Gemini 2.5 Flash model.

### Changed files and verification
- Updated this work log and refreshed the local Graphify index. Reviewed the existing optional opinion merge and official provider documentation. No application code changed. Application tests were not rerun.

### Remaining work and known limitations
- The suggested providers are not integrated. Test local inference with `ollama run qwen3.5:4b` and synthetic Arabic and English messages before measuring performance or adding an adapter. Hardware capacity, response quality on Jordanian Arabic and hosted account quotas were not tested. Keep the rule-based scan available when optional inference fails.

## 2026-11-17 — Model choice for the AmanLink demo

- Recommended GroqCloud Free with `gpt-oss-20b` for a lightweight demo using synthetic data and explicit consent. A read-only runtime memory check reported about 7 GiB visible to the development machine, making a Qwen 3.5 4B deployment alongside both app services uncertain without measurement. For real private messages, prefer Ollama on a host with sufficient resources or use the existing local rules alone.
- Reviewed the provider documentation and checked the local machine's reported memory. `git diff --check -- docs/WORK_LOG.md` is the documentation check. This work log and the refreshed Graphify index are the only outputs. Neither inference speed nor Arabic analysis quality was measured. No model was installed and no application tests were required for this recommendation.

## 2026-11-17 — AmanLink X Phase 0 assessment

### Summary

- Queried the existing graph and verified Universal Scan, shared web/mobile services, consent, Normal/Expert projections, the header-only redirect observer, and both evaluation implementations against the working tree.
- Documented a five-person implementation matrix, lab threat model, open-source dependencies, licensed dataset candidates, domain/template-held-out evaluation and graduation demo. The proposed demo starts with offline fixture analysis and allows an actual fixture browser only after isolation is verified. The study starts with CPU-only URL A/B and a separately reported controlled A/B/C comparison. Candidate ML remains advisory for the experimental prototype.
- Documented the Laravel support/advisory blocker and the link-provider coverage defect. The latter reports providers as used when consent is enabled and can interpret malformed responses as no-hit results. These findings are pending implementation and regression checks.

### Changed files

- `docs/AMANLINK_X_PLAN.md`, this log and the generated local Graphify index. Phase 0 was documentation and verification. Application changes require explicit plan approval.

### How to test

- From `engine/`, `.\venv\Scripts\python.exe -B -u -m unittest -v tests.test_independent_evaluation tests.test_evaluation_v2` passed 11 tests. `.\venv\Scripts\python.exe -B -u -m unittest -v tests.test_message_rules.ArabicMessageRulesTest tests.test_redirect_analysis.RedirectAnalysisTest tests.test_universal_probe.UniversalProbeTest` ran 34 tests with 33 passes and one opt-in OCR skip. Broader attempts including async endpoint tests stalled. A standalone Python `socket.socketpair()` probe also stalled during loopback setup. Those attempts were interrupted and no async endpoint pass is claimed.
- From `laravel/`, `php vendor/bin/phpunit --filter 'UniversalScanTest|ExperienceLevelTest|EvaluationLabV2Test|RedirectAnalysisTest|SecurityHardeningTest' --exclude-group live-engine --no-progress --do-not-cache-result` stopped before running cases because PHP could not read `vendor/autoload.php` in this session. The file exists on disk.
- From the root, `node --test laravel/tests/browser/universal-scan.test.mjs laravel/tests/browser/redirect-loading.test.mjs laravel/tests/browser/experience-export.test.mjs` passed 10 tests. `git diff --check -- docs/WORK_LOG.md` and the plan's 20 relative links and whitespace checks passed.
- `graphify update . --no-cluster` completed without an LLM. The follow-up query returned the plan and its research and implementation headings. The graph contained 3,424 nodes and 6,851 edges. A local audit found zero excluded paths among 506 source paths. Graphify emitted a Windows path-normalization warning and skipped files with unsupported formats or no extractable symbols.

### Known limitations and remaining work

- Docker CLI/Compose are installed but the Linux engine pipe was unreachable. WSL enumeration returned access denied. Browser isolation and full app integration remain unverified. No external scan or live suspicious navigation was performed. Current bridge connectivity and fresh package audits were outside the measured baseline.
- No model was trained and no dataset was downloaded. A rights-cleared independent Arabic SMS cohort and measured browser evidence are still pending. The plan includes labeled simulation and explicit unavailable coverage when valid recordings or a qualified runner are absent.

## 2026-11-17 — Permanent 8GB AmanLink X architecture revision

### Summary

- Revised `docs/AMANLINK_X_PLAN.md` to make 8GB installed RAM, without upgrades, a permanent architecture constraint. Retained Smart Sandbox, Ghost Identity, Local AI, Attack Prediction, Auto Protection, Self-Healing, Normal/Expert reporting and Universal Scan integration as required final deliverables. This revision supersedes the earlier conditional Self-Healing scope and deadline-related reductions.
- Added a feasibility matrix for all eight capabilities, on-demand execution, one cross-process expensive-task gate, zero raw-input queue, sequential CPU-only training/evaluation, finite proposed memory/time limits and per-stage admission. Shared analysis/fusion versions supply both presentations. The completion ledger requires real entry points, tests, resource measurements, approval/activation/rollback and honest per-mode status.
- Specified a free separately deployed Linux QEMU/KVM/libvirt browser worker, management separation, host-enforced egress, privacy/cleanup and qualification gates. Live untrusted browser execution stays disabled on the laptop. The local controlled lab actually parses fixture HTML and enforces actions. Controlled simulations, provenance-bound recordings and actual isolated execution have separate bilingual labels.

### Changed files

- `docs/AMANLINK_X_PLAN.md`, this log and the generated local Graphify index. This is the revised architecture for approval under the user's plan-first instruction.

### How to test

- `engine/venv/Scripts/python.exe -B -` with an in-memory Python `unittest` harness passed seven documentation checks in 0.034 seconds. Checks cover all eight mandatory scope entries and feasibility rows, finite resource defaults, the live isolation boundary, all three bilingual origin labels, mandatory Self-Healing lifecycle, approval boundary, Markdown layout and all 20 repository-relative links. The first harness run had an incorrect table-header/column count assumption; correcting that assertion yielded the passing run. The plan rows themselves were present.
- A read-only standard-library `GlobalMemoryStatusEx` probe measured 6.94 GiB OS-visible RAM and 0.62 GiB available. The plan distinguishes this snapshot from installed capacity and from its proposed budget targets. Training, inference and isolated-worker resource budgets remain unmeasured design targets.
- Application PHPUnit, engine endpoint tests and browser suites were not rerun for this documentation-only change. The Phase 0 baseline above records their previous outcomes and environment blockers. Per-phase implementation must run its relevant suites and actual OS resource tests after revised-architecture approval.
- `git diff --check -- docs/AMANLINK_X_PLAN.md docs/WORK_LOG.md` passed. `graphify update . --no-cluster` completed without an LLM, producing 3,437 nodes and 6,864 edges. The follow-up query returned the permanent requirement, resource architecture, feasibility matrix and separate-worker sections. All 506 source paths passed the exclusion audit. Graphify emitted its existing Windows path-normalization warning and unsupported-format notices.

### Known limitations and remaining work

- The separate Linux machine's availability, authorization and isolation qualification remain unresolved. An external runtime blocker cannot be reported as verified execution or silently close its delivery item. Current free RAM is below the proposed heavy-task reserve and requires admission failure or later execution when sufficient memory is available.
- Application code, model training and worker deployment follow approval of the revised architecture. Every final capability remains in the acceptance checklist. Runtime measurements and tests are mandatory for each implementation increment.

## 2026-11-17 — Approved AmanLink X implementation, resource and controlled-lab increments

### Completed and tested increments

- The user explicitly approved application implementation. Added real Windows Job Object commitment/CPU/process-tree enforcement, a named cross-process mutex, RAM/commit admission, bounded pipes, finite deadlines, child cleanup and a secret-free environment. The existing evaluation endpoints now use this worker and preserve their success contracts. Resource errors are bilingual and mapped through Laravel's shared ScanGateway.
- Added the controlled form laboratory with actual HTML parsing, ephemeral synthetic field generation, pre-dispatch protection and an in-memory legitimate-action sink. Distinct lab/identity consent, unchanged credit balance, request-only results and Normal/Expert projections are tested at `/lab/defense`. Timelines explicitly identify controlled simulation. Existing Message Lab also receives evidence-linked hypothetical stage reasoning.
- Initial actual bounded training succeeded in a separate CPU research venv. Passive artifact validation/inference, administrator review/activation/rollback and the independent URL experiment are being integrated. These latter components remain in progress until their relevant tests pass.

### Tests and measurements

- Baseline outside execution-environment restrictions passed 63 selected Laravel tests / 661 assertions and 19 Python credential/security tests. Earlier PHP autoload and asyncio loopback failures were environment restrictions, and the isolated test commands succeeded under reviewed escalation.
- `engine/venv/Scripts/python.exe -B -u -m unittest tests.test_resource_limits tests.test_evaluation tests.test_evaluation_v2 -q` passed 25 tests, including actual commitment refusal, wall timeout, descendant cleanup, parent death, cross-process exclusion and real endpoint evaluation. `php vendor/bin/phpunit --filter 'ResourceExecutionTest|EvaluationLabV2Test|ScanServiceArchitectureTest' --no-progress --do-not-cache-result` passed 24 tests / 229 assertions.
- `unittest tests.test_controlled_lab -q` passed 10 tests and `php vendor/bin/phpunit --filter ControlledLabTest --no-progress --do-not-cache-result` passed 4 tests / 43 assertions. Earlier new-test fixture issues were corrected before these passing runs.
- Actual controlled-lab run measured 23,048,192 bytes peak commitment, 32,112,640 bytes sampled peak tree resident memory and 1.343 seconds. Actual 240-row synthetic regression training measured 110,870,528 bytes peak commitment, 144,535,552 bytes sampled peak tree resident memory and 8.553 seconds; artifact JSON was 1,605 bytes. These synthetic measurements establish workflow/resource behavior, not field accuracy.
- Calibrated initial runtime defaults downward from the proposed upper budgets to a 256 MiB reserve, 64 MiB lab/inference cap, 128 MiB evaluation cap and 256 MiB training cap. System admission remains mandatory and can reject a job. Limits remain finite and configurable without editing secrets.

### Changed paths and remaining work

- Resource design/core/worker/measurement CLI/tests, evaluation endpoint and Laravel error integration; controlled lab design/core/fixtures/tests, attack reasoning, new Laravel service/controller/view/translations/routes and workspace entry; local-model training/runtime/registry and research tooling under active implementation. Relevant paths are `docs/AMANLINK_X_*`, `engine/core/{resource_limits,controlled_lab,attack_reasoning,local_model,model_training}.py`, `engine/tools/`, `engine/tests/`, `engine/lab_fixtures/`, `engine/research-requirements.txt`, `laravel/app/Services/DetectionRegistry.php` and corresponding Laravel lab/model surfaces.
- scikit-learn 1.9.1 and its CPU dependencies were installed only in `.run/research-env`. Public PhiUSIIL data were downloaded and sampled in memory; exported model/research outputs contain coefficients and metadata only. No user submissions, application secrets or environment files were changed by this implementation.
- The external Linux isolation host remains unavailable. Browser qualification, recorded observations and the full model lifecycle/integration verification remain open. All eight capabilities remain in scope. Graphify refresh and final comprehensive verification will follow the implementation increments.

## 2026-11-17 — AmanLink X implemented increments and final verification

### Summary

- Implemented the approved 8GB architecture without dropping any of the eight capabilities. The current per-capability delivery ledger and operational instructions are in `docs/AMANLINK_X_IMPLEMENTATION.md`. Real isolated browser deployment remains an explicit external dependency, not a completed capability claim.
- New intensive jobs execute on demand through one cross-process gate with current physical/commit admission, Windows Job Object commitment/CPU/process caps, finite pipe/input/output/time bounds, descendant cleanup and a secret-free child environment. Heavy upload paths acquire the same gate before multipart parsing. Existing image/OCR workers retain their existing input/worker policies; this does not impose a Job Object on the complete Laravel/OS footprint.
- Implemented authored HTML analysis, actual allowed/blocked in-memory form dispatch, ephemeral Ghost Identity, bilingual observed-stage/hypothetical-next-step reasoning, request-only shared Normal/Expert reporting and provenance-validated replay at `/lab/defense`. The recordings were captured from actual local fixture runs and retain `capture_origin=controlled_simulation`; they are not recorded browser visits.
- Implemented real CPU training in a separate research venv, passive JSON inference without sklearn in the serving environment, shared link/message/SMS/Universal Scan integration, administrator train/compare/reject/approve/activate/rollback, approval binding and revision-checked transactional history. No production model was activated. Real end-to-end synthetic workflow tests use an isolated in-memory database.
- Implemented the separate Linux broker, guest browser runner, TLS client, guest payload allowlist and systemd resource units. Live arbitrary URLs remain schema-rejected. The broker/guest deployment and actual KVM/Chromium qualification require an authorized separate host and remain unverified. The laptop's ordinary scans, reporting, local lab and replay operate independently of that worker.
- Corrected URL-provider coverage: relevant consent permits a check but does not establish completion; malformed, pending, empty-statistics and unavailable responses cannot become successful checks. Valid empty Safe Browsing responses follow that provider's documented no-match contract. No real provider check or live suspicious navigation was performed during this implementation.

### Changed files

- Architecture, implementation and research/security notes: `AGENTS.md`, `.graphifyignore`, `README.md`, `docs/AMANLINK_X_PLAN.md`, `docs/AMANLINK_X_{IMPLEMENTATION,RESOURCES_DESIGN,LAB_DESIGN,LOCAL_AI_DESIGN,WORKER_DESIGN,PROVIDER_COVERAGE_DESIGN}.md`, and this log.
- Engine core: `resource_limits.py`, `controlled_lab.py`, `lab_recordings.py`, `attack_reasoning.py`, `local_model.py`, `model_training.py`, `isolated_worker.py`, `request_security.py`, `message_analyzer.py`; endpoint integration in `engine/main.py`; `external/{apis,url_reputation}.py`; bounded worker, resource measurement, capture and training CLIs in `engine/tools/`; pinned `engine/research-requirements.txt`; authored fixtures/recordings, metadata-only experiment and dedicated tests under `engine/`.
- Laravel: `DetectionRegistry`, `DetectionModel`, `ControlledLab`, corresponding controllers, additive registry migration, model/lab Blade views, Arabic/English `defense_lab`, `detection`, `scan_service` text, routes/config and shared ScanGateway/EvaluationLab/ScanPresentation/MobileScanResult/ScanRecorder/UniversalScan integration. Added focused feature tests and `tests/Integration/LiveDefenseEngineTest.php`. Workspace and Universal Scan results link to the separate controlled laboratory. Existing unrelated dirty work was preserved.
- Separate worker source and installation/qualification instructions: `sandbox_worker/`.

### Tests run and outcomes

- Final engine command, from `engine/`: `venv/Scripts/python.exe -B -u -m unittest discover -s tests -q` — **286 tests, OK, 2 skipped**, 90.201 seconds. The skips are explicit live public RDAP and opt-in Universal Scan OCR integration. Other native Windows OCR tests ran. Existing Pydantic deprecation, deliberately large-image PIL warnings and asyncio debug timing messages are not suppressed.
- Full Laravel command, from `laravel/`: `php vendor/bin/phpunit --exclude-group live-engine --no-progress --do-not-cache-result` — **288 tests / 4,586 assertions passed**, 94.295 seconds. Subsequent final affected-feature run with `--filter 'DetectionRegistryTest|ControlledLabTest|ResourceExecutionTest|UniversalScanTest'` — **30 tests / 313 assertions passed**, 6.101 seconds.
- Real Laravel/FastAPI integration: `php vendor/bin/phpunit --group live-engine --filter LiveDefenseEngineTest --no-progress --do-not-cache-result`, with `AMANLINK_LIVE_ENGINE=1`, a dedicated temporary `127.0.0.1:8002` engine, synthetic process-local bridge credentials and SQLite `:memory:` — **2 tests / 29 assertions passed**, 11.438 seconds. Tests cover actual controlled/replay responses, distinct origins, worker consent, real training/comparison/approval/activation and actual Universal Scan model use with one credit. The owned temporary engine was stopped and test environment restored afterwards. Initial test assertions used the wrong dispatch field and assumed a raw Universal Scan view; corrected assertions now check the actual projected view and metadata. No application workaround was needed.
- Final resource/evaluation regression command: `venv/Scripts/python.exe -B -u -m unittest tests.test_resource_limits tests.test_evaluation tests.test_evaluation_v2 -q` — **27 passed**, including request-scoped official-reference propagation into the bounded evaluator and retained-traceback cleanup. Covered actual OS commitment refusal, timeout, process-tree/parent-death cleanup, output bounds and cross-process exclusion.
- Browser JavaScript command from root: `node --test (Get-ChildItem laravel/tests/browser -Filter '*.test.mjs' | ForEach-Object FullName)` — **32 passed**. These are automated JavaScript tests; no visual desktop-browser qualification is claimed.
- Tests requiring PHP dependency reads, local asyncio sockets and actual Windows enforcement ran under reviewed execution escalation. One earlier simultaneous full PHP/Python run caused an actual low-memory admission rejection in an evaluation test. Sequential reruns passed; the admission rule was retained. Run expensive suites sequentially on this machine.
- Applied only `php artisan migrate --path=database/migrations/2026_11_17_000001_create_detection_model_registry.php --force --no-ansi` to the local application database — completed successfully. The unrelated pending public-content migration was not applied. Production credentials and `.env` files were not edited.
- `git diff --check` passed (existing CRLF conversion notices only). All local Markdown links across the seven AmanLink X documents resolved. `php -l tests/Integration/LiveDefenseEngineTest.php` passed.

### Measured resources and research outcome

- Final actual inference: 27,324,416 bytes peak commitment, 34,701,312 bytes sampled peak tree RSS, 0.424 seconds, under a 64 MiB commitment cap. Final actual legitimate controlled dispatch: one received action, zero blocked, 27,312,128 bytes peak commitment, 35,520,512 bytes sampled peak tree RSS, 0.429 seconds, under the same cap. Earlier cross-origin execution verified one blocked action and zero dispatched.
- Final real public-data CPU training: 2,000 in-memory UCI PhiUSIIL rows, 116,252,672 bytes peak commitment, 150,196,224 bytes sampled peak tree RSS, 8.139 seconds, 256 MiB commitment ceiling; passive artifact 1,814 serialized bytes. RAM reserve defaults to 256 MiB; evaluation cap is 128 MiB, lab/inference/client 64 MiB. Admission may reject later jobs as available RAM changes. These child measurements do not represent the entire application's memory.
- The 400-row grouped public holdout recorded A rules: 2 TP / 0 FP / 198 FN / 200 TN, B rules+model: 200 TP / 0 FP / 0 FN / 200 TN. The independent five-case benign regression set produced **five warnings**, and the legitimate authored form remained a false positive in the separate controlled A/B/C report. **The release gate rejected this candidate.** The source subset has 1,000 HTTPS benign and zero HTTP benign URLs, versus 515 HTTP/485 HTTPS phishing URLs. Source bias, inspected prototype data and unsupported Arabic-text/browser modalities prevent field-accuracy claims. Results and resource costs are in `engine/models/phiusiil-local-v1.json`, without raw corpus rows. No model is activated in the local application registry.
- `graphify update . --no-cluster` completed locally without an LLM: 3,786 nodes / 7,840 edges at the implementation refresh. The follow-up query located `DetectionRegistry`, `ControlledLab`, resource supervision and the isolated client. Auditing 551 indexed source paths found zero environment files, private/runtime/dependency/upload/database/log paths or excluded authored lab fixtures. The existing Windows root-normalization warning and unsupported/no-symbol file notices remain. The final work-log refresh follows this entry.

### Known limitations and concrete remaining work

- Provide an already-authorized Linux/KVM machine with at least 4 GiB available as the initial external qualification target, an immutable guest image, private TLS management and the dedicated worker credential. Build/install the allowlisted payload, run all six qualification groups in `sandbox_worker/README.md`, and retain actual image/browser/policy digests and observed cleanup/egress results before marking browser execution verified. No live untrusted URL mode is enabled. No hardware upgrade to this laptop is required.
- A production-quality model still requires a rights-cleared independent corpus and a candidate that passes the fixed benign and configured comparison gates; the current public-data candidate is rejected. Arabic-specific learned-message accuracy is unmeasured. Administrator approval and activation apply to a concrete evaluated model, separately from the user's approval to implement this architecture.
- The existing Laravel 11 support/advisory release blocker from Phase 0 remains open. These changes establish a tested local prototype and do not certify public production deployment. External providers and actual KVM/browser isolation were not exercised; broader existing live-engine tests were not rerun as a group in this increment. The two new actual-engine integration tests above did run successfully.

## 2026-11-17 — Local startup instructions

- Summary: answered the user's startup question by querying the existing graph and checking `start.ps1`, README quick-start instructions and the AmanLink X runbook. From the project root, `./start.ps1` starts/reuses the loopback engine on port 8000 and web service on port 8080. Open `http://localhost:8080`; authenticated lab and administrator model paths are `/lab/defense` and `/admin/evaluation/models`.
- Changed files: this work log only; application code and configuration are unchanged.
- Verification: read the actual launcher and documented routes. No services were launched and PHPUnit/Python suites were not repeated for this instruction-only task; their implementation results are recorded above. Refresh the local graph with `graphify update . --no-cluster` and query the startup entry.
- Limits: existing PHP/Python dependencies and application setup are prerequisites. Account/admin access is required for the respective authenticated pages. Separate browser-worker qualification and the model release gates remain as documented above.

## 2026-11-17 — Capability and evidence walkthrough

- Summary: reviewed the actual lab/model/Universal Scan routes and representative controlled-dispatch, resource, model-registry and real-service integration tests to explain what was delivered, where to use it and how the prior verification was performed. The whole-project suite counts must not be presented as counts of only newly added tests or as field-accuracy measurements.
- Changed files: this work-log entry only. No application code, configuration, model approval or deployment changed.
- Verification: queried Graphify; inspected `engine/tests/test_controlled_lab.py`, `test_resource_limits.py`, `test_local_model.py`, `test_isolated_worker.py`, `laravel/tests/Feature/DetectionRegistryTest.php`, `laravel/tests/Integration/LiveDefenseEngineTest.php`, the actual routes and the saved public experiment. Confirmed the public artifact exists, `release_evaluation.passed=false` and five benign-regression warnings. PHPUnit/Python suites were not rerun for this explanatory review; the exact previously executed commands/results are in the implementation verification entry above. Test-only transport fixtures and the actual temporary-service integration runs were explicitly distinguished.
- How to inspect: after startup/sign-in use `/lab/defense` for controlled scenarios and replay, `/scan/auto` for Universal Scan and `/admin/evaluation/models` for administrator model management. With identity exercise consent, the legitimate local scenario permits one in-memory action; cross-origin/insecure scenarios block the attempted sensitive action with zero dispatches. Expert mode exposes the corresponding timeline. These are authored controlled runs, not actual malicious-site visits.
- Known limits: prior passing tests demonstrate the exercised behavior, not universal threat-detection accuracy. Real external providers and Linux/KVM/Chromium isolation were not verified in those runs. The public-data candidate remains rejected and the baseline rules remain usable. The local graph is refreshed without an LLM and queried after this entry.

## 2026-11-17 — VMware/Linux isolation feasibility on the 8GB host

- Summary: the user confirmed VMware/Linux is on the same 8GB laptop. A Linux VM can be configured for controlled offline experiments, subject to actual memory and isolation checks. VM presence alone does not qualify live untrusted browser analysis or establish the separately deployed worker requirement. The current implemented broker targets QEMU/KVM; no VMware lifecycle adapter or deployment qualification is claimed.
- Proposed controlled setup: disconnect the VM's network for authored offline cases, disable shared folders/clipboard/drag-and-drop/device passthrough, use a dedicated guest without application credentials/private inputs, and enforce finite resources with sequential execution. A clean snapshot is a reset aid and does not establish guest/host isolation or metadata-only disk handling; writable guest state, swap, logs and cleanup still require verification before integration. No numeric guest allocation was accepted without measurement.
- Verification: queried the existing graph and reviewed the worker architecture. A read-only `core.resource_limits.available_memory()` probe reported 767,320,064 bytes available physical memory (about 732 MiB), 7,448,702,976 bytes OS-visible and 9,698,787,328 bytes commitment headroom. This transient snapshot is not the guest's memory measurement and does not establish whether the VM was running. Standard VMware installation paths were not observed; this is not proof of absence and the specific VM/version/configuration was not inspected.
- Primary references: Broadcom's [networking types](https://knowledge.broadcom.com/external/article?legacyId=1006480) explains that Host-only includes the host and other VMs and NAT provides outbound network access. Thus neither is an air gap. Broadcom's [Workstation FAQ](https://knowledge.broadcom.com/external/article?legacyId=90112) describes disabling network connections. These network properties do not prove a full security boundary.
- Changed files: this work log only. No VM settings, services, application code, environment files or live-analysis switch were changed. PHPUnit/Python suites were not repeated because no runtime implementation changed; the memory probe and source/reference review are the verification for this feasibility answer.
- Remaining work/limits: inspect the exact VM and patched hypervisor, select a measured controlled resource budget, configure and test all guest/host channels and transient storage, implement a VMware-specific dispatch path if selected, and record actual qualification results. Keep live untrusted browsing disabled. Ordinary AmanLink local checks remain available without this VM.

## 2026-11-17 — Concrete existing VMware candidate identified

- Summary: progressed the user's request for a practical solution with a read-only VMware inventory/configuration inspection. Under reviewed escalation, `vmrun.exe list` reported zero running VMs. Its executable reports version `26.0.0 build-25388281`. VMware's registered inventory includes an existing Ubuntu Server 22.04 candidate named VM1; the VMX exists and declares `guestOS=ubuntu-64`, `memsize=1024` MiB and two virtual CPUs. The declared filename/guest type does not verify the installed OS or its patch/provenance state.
- Proposed next implementation: retain AmanLink's ordinary services on Windows; prepare a dedicated controlled offline browser guest based on a verified clean Ubuntu Server environment, launch intensive work sequentially with measured resource admission, disable network/shared integrations/devices, verify ephemeral browser storage and cleanup, and implement/test a VMware dispatch adapter. Existing unrelated lab VMs should retain their configuration. Guest/browser memory feasibility must be measured before selecting a final allocation. If the laptop cannot admit a measured browser workload, qualified separate-host execution remains the path for that workload; do not overcommit RAM or fabricate completion.
- Findings: VM1 currently enables a custom virtual network adapter, USB/EHCI, 3D acceleration and a thinprint serial device. It was not started. These settings are not a verified isolation profile. No lock directory was listed in its directory. The guest image's current contents, account state and actual memory usage remain uninspected. A standard-folder search alone had missed the registered Linux machines; the per-user VMware inventory supplied their locations.
- Changed files: this log only. No VMX file, virtual disk, application code, environment, service or user program was changed or stopped. No VM credentials or full configurations were printed; inspection selected only VM paths/names and non-secret resource/integration fields.
- Tests/verification: queried Graphify, read the prior feasibility entry, executed the read-only VMware CLI inventory and checked selected VMX fields. PHPUnit/Python runtime suites were not repeated for this inspection-only task. `git diff --check -- docs/WORK_LOG.md` and the local Graphify refresh/query follow the entry.
- Known limitations: this identifies an actionable controlled-lab candidate and does not complete its hardening, guest installation, VMware integration or browser qualification. The existing implemented worker remains QEMU/KVM-specific. Same-host VMware use does not establish a separate physical worker, and live untrusted browser analysis remains disabled.

## 2026-11-17 — VM versus Docker isolation explanation

- Summary: explained the difference between a hardware-virtualized guest with its own kernel and ordinary Docker process/container isolation sharing a Linux kernel. A correctly configured VM generally supplies the stronger isolation boundary for this project's untrusted-browser threat model; containerization is useful for application packaging and resource/process limits but is not automatic browser qualification.
- Primary verification: [Docker's container introduction](https://docs.docker.com/learn/content/what-is-a-container/) explicitly compares the kernel-sharing and VM boundaries; [Docker platform FAQs](https://docs.docker.com/faqs/platform/) explains that Docker Desktop Linux containers on Windows run inside a managed Linux VM. Thus container lightness must not be mistaken for eliminating VM overhead on this Windows laptop. Enhanced isolation or VM-backed runtimes can change specific container boundaries and are outside the ordinary-container comparison.
- Changed files: this work log only. No Docker/VMware setting, application code, service or model changed.
- Tests: reference and architecture review only; PHPUnit/Python runtime suites were not rerun because no implementation changed. Local Graphify refresh/query and `git diff --check -- docs/WORK_LOG.md` verify the documentation update.
- Limits/recommendation: retain the existing lightweight Laravel/FastAPI setup; qualify an on-demand VM for the controlled browser workload rather than treating a default Docker container as sufficient isolation. Memory consumption and all host/guest integrations still need actual measurement and deployment tests. Neither technology's name guarantees safety; live untrusted browser execution stays disabled pending qualification.

## 2026-11-18 — Detection assurance and authentication false-positive regressions

### Summary

- Responded to the request for complete isolation and near-perfect benign/malicious classification with an explicit evidence/assurance contract. No universal 100% guarantee, invented calibrated probability, unconditional company-domain allowlist or hidden verdict change was introduced. Isolation and detection accuracy are separate properties; even no provider detection does not establish harmlessness.
- Actually exercised six authored offline URL examples: ordinary Google sign-in, long Google sign-in, long Microsoft OAuth-style sign-in and ordinary reserved example login produced `no_warning`; a Google-looking userinfo authority produced `potential_threat`; a foreign hostname carrying a Google brand token produced `use_caution`. These observations establish lexical behavior on those strings, without visiting the remote destinations or proving their live safety.
- Added two persistent regression methods covering authentication/long-query false positives and actual foreign-authority parsing. Tests require the existing caution about safety in summaries and preserve strong warnings for structural deception. The current rules already satisfied these cases; production scanning rules and thresholds were unchanged.
- Documented separate-modality evaluation, independent verified labels, held-out grouping, false-positive/miss counts, unavailable counts, confidence intervals and resource costs as prerequisites for new accuracy claims. The existing rejected public-data model and unqualified browser worker remain explicitly unresolved.

### Changed files

- `engine/tests/test_link_scanner.py`: two new offline lexical regression methods with six URL cases; no user credentials or session tokens.
- `docs/AMANLINK_X_ASSURANCE_DESIGN.md`: bilingual assurance contract, research references, test scope, model/data limits and isolation qualification boundary.
- `docs/AMANLINK_X_IMPLEMENTATION.md`: linked the assurance contract from the runbook.
- This work log and refreshed local Graphify index. No VM setting, application business logic, provider consent, model activation or environment file changed.

### Tests and verification

- From `engine/`, `venv/Scripts/python.exe -B -m unittest tests.test_link_scanner tests.test_weighted_links -v` — **26 tests passed**, 2.869 seconds, under reviewed escalation permitting local asyncio loopback. The first restricted run passed all 13 lexical cases but stalled starting the existing async endpoint tests; it was interrupted and the complete command was rerun successfully outside that restriction. Existing Pydantic deprecation and asyncio debug timing warnings remain visible.
- A separate direct in-memory probe produced the six observations above; it contacted no external scanner or target site. Browser isolation, live provider and multi-modality field accuracy were not tested by this increment.
- PHPUnit and the full Python/JavaScript suites were not repeated: application runtime code was unchanged and the affected Python link/weighted endpoint suites passed. Earlier full-suite results remain in the implementation entry and must not be presented as a new run.
- Reference review used primary VirusTotal no-detection/false-positive documentation, Google Drive content protection and Broadcom VMSA-2025-0004. The historical VMware advisory is evidence that hypervisor boundaries need updates/qualification, not a diagnosis that the installed VMware version is vulnerable.
- Final whitespace/local-link checks and `graphify update . --no-cluster` followed by a query of the new assurance/regression feature refresh the project memory without an LLM.

### Known limitations and remaining work

- No universal 100% isolation or correct-classification claim is supportable. Sample accuracy, no detections, a signed/official platform, HTTPS, a company name and a successful controlled run must not be converted into a guarantee for every future input.
- A representative rights-cleared independent cohort is still needed for each modality before making a measured near-perfect-performance claim. Existing prototype gate defaults do not certify that claim. The public-data candidate remains rejected; no production model was approved or activated.
- The existing Ubuntu/VMware candidate still requires clean-guest inspection, hardening, a VMware dispatch adapter, actual browser memory measurements and real isolation/cleanup qualification. Live untrusted execution remains disabled; ordinary local analysis and controlled/replay modes remain available under the permanent 8GB architecture.


## 2026-11-18 — React Studio interface inspired by the supplied ProFinance reference

### Summary

- Read the existing Graphify graph and relevant frontend/assurance work-log entries, inspected the real reference image, and documented the redesign before implementation in `docs/REACT_EXPERIENCE_DESIGN.md`. Used the supplied Conceptzilla reference for its lime/white/charcoal composition, large headings and layered imagery; authored original shield/orbit artwork and fresh bilingual home/catalog copy. No copied finance branding, invented statistics, example verdicts or fabricated scan evidence.
- React owns the persistent header/footer, responsive navigation, interactive home, tool search/filtering and 15-tool catalog. A same-origin, no-store transport handles internal navigation and ordinary forms without replacing the full document. Existing specialist forms are explicitly retained as Laravel-rendered fragments within React, not falsely described as entirely rewritten JSX. Business logic, authentication, external-provider consent and the eight AmanLink X capabilities remain in the existing services/routes.
- OAuth, external links, downloads, hashes, custom JSON forms and expired-CSRF recovery preserve their appropriate flows. POST output never adds a POST-only scan URL to history; a failed POST is not automatically retried. History contains no page snapshot, request body or scan result; back/forward fetches a fresh GET. Competing GETs cancel older transitions; ordinary POST duplicate submission is blocked while pending.
- Added page lifecycle registration and cleanup across existing camera, upload, chart, message, Universal Scan, family, image-privacy, speech, password and expert-export adapters. Global listeners are abortable, pagehide cleanup also executes on client transitions, chart/timer cleanup is explicit, and inert JSON expert metadata remains available for user-triggered export. Native links/forms retain a fallback when the React bundle is unavailable. No application secret/environment/model state was modified.
- Replaced the home/workspace presentation and unified the shared controls, footer, error/offline styling and install theme. All new user-facing copy is Arabic/English, with RTL/LTR. Built assets are included; Node is a build-time dependency, with no additional runtime service on the 8GB host.

### Changed files for this task

- React sources: `laravel/resources/js/app.jsx`, `screens.jsx`, `icons.jsx`, `navigation.mjs`; build configuration and dependencies: `laravel/package.json`, `package-lock.json`, `vite.config.js`, `laravel/public/build/amanlink.js`, `laravel/public/build/.vite/manifest.json`.
- Presentation/data: `laravel/app/Services/Web/ReactPresentation.php`, `laravel/lang/ar/studio.php`, `laravel/lang/en/studio.php`, `laravel/public/css/studio.css`, shared palette in `laravel/public/css/app.css`.
- Views: `laravel/resources/views/layouts/app.blade.php`, `home.blade.php`, `scan/index.blade.php`, `components/legal-footer.blade.php`, `errors/friendly.blade.php`.
- Lifecycle: new `laravel/public/js/page-lifecycle.js`; adapted `app.js`, `safety.js`, `call.js`, `upload.js`, `family-alerts.js`, `experience.js`, `universal.js`, `image-privacy.js`, `fraud-speech.mjs`, `password-exposure.mjs`. `image-privacy.js` was already an untracked application file when this task began; its functional logic is preserved and wrapped for lifecycle initialization.
- Offline: `laravel/public/offline.html`, `service-worker.js`, `manifest.webmanifest`. Only static public assets are cached; private pages/POSTs/results are not added to the cache.
- Tests: `laravel/tests/Feature/ReactExperienceTest.php`, `tests/frontend/navigation.test.mjs`, `lifecycle.test.mjs`, opt-in `preview-router.php` and its `README.md`; updated presentation expectations in `AuthenticationTest.php`, `ProductPassTest.php`, `UniversalScanTest.php`, `UiDesignTest.php`, and `tests/browser/legal-public-shell.test.mjs`. The existing auth/consent/data-retention assertions remain enforced. No net change to `InterfaceAuditTest.php`.
- Documentation/memory: this work log, `docs/REACT_EXPERIENCE_DESIGN.md`, README startup/build section and `.graphifyignore` exclusions for generated bundles and UI/reference pictures. Other pre-existing dirty/untracked files were not reverted or treated as this task's changes.

### Tests and verification

- Final full Laravel command from `laravel/`: create `storage/framework/views/phpunit-react`, set process-local `VIEW_COMPILED_PATH` to that directory, then `php vendor/phpunit/phpunit/phpunit --colors=never --no-progress --log-junit storage/framework/testing/react-final.xml` — **305 cases, 291 passed, 14 skipped, zero failures/errors, 4,649 assertions**, 2:01.529 wall time / 120 MiB reported maximum test memory. The skipped cases require explicit `AMANLINK_LIVE_ENGINE=1` and a running local Python engine; those live integration checks were not claimed as executed. Source PHP access required reviewed escalation after the restricted first attempt could not load vendor autoloading.
- Earlier complete runs caught old home/catalog/theme assertions that were deliberately updated for the new requested interface. A few HTTP 500 view renders appeared only in broad runs while local previews used the same compiled-view directory; isolated reproductions passed. The final complete run used a separate compiled-view directory and passed all enabled cases. This records the observation without claiming an independently proven cause for every earlier transient failure.
- Targeted Laravel checks also passed: 7 React/interaction tests (131 assertions), 62 affected routing/auth/consent/public-view cases (1,181 assertions), 15 email/design cases (660 assertions). Their counts are subsets of the full suite, not additional independent product capabilities.
- Final `npm test` — **39 tests passed**, covering existing specialist JavaScript behavior plus cancellation, history safety, native destinations, bilingual search, repeated lifecycle cleanup and the real browser fetch receiver regression found during UI QA. The test transport and controlled QA account are test-only fixtures; scanners return no fabricated production results.
- `npm run build` — successful production Vite build; final bundle size and gzip estimate are recorded in the build output. Initial build copied public assets because of Vite's default public directory behavior; `publicDir:false` corrected that, and the final output contains only the compiled bundle and its manifest.
- PHP lint passed for the new presentation service and opt-in preview router; `node --check` passed for public JS adapters; final diff whitespace check passed (existing Git CRLF conversion notices are informational).
- Real browser QA: English/Arabic guest home, language POST with a live session, dynamic tool selector, authenticated catalog search, QR/link screen transitions, back navigation, initially unchecked external consent, mobile menu and Escape. `data-transition-revision` increased to 1 and 3 on specialist transitions, verifying that the document was not replaced. Actual observed viewport widths were 304 px and 1,265 px, with no horizontal document overflow at the narrow width. The browser viewport override did not change those observed sizes; no 390 px result is claimed.
- Authenticated UI QA used the explicit loopback-only `tests/frontend/preview-router.php` with a newly seeded synthetic account and SQLite `:memory:` per request, array sessions and a separate compiled-view directory. It creates no persistent account and no manufactured scan result. The regular app's language transition was tested separately because array sessions deliberately do not persist across QA requests.
- Saved public-home screenshots only: `output/react-ui/home-ar-desktop.jpg`, `output/react-ui/home-ar-mobile.jpg`. No scan input, user upload or private result is in these pictures. Reference pictures and UI screenshots are excluded from Graphify.
- Python unittest was not rerun: no engine source or scan algorithm changed. This UI task did not contact external scan providers, exercise actual browser isolation, activate a model or publish the app.
- Local Graphify refresh/query and final source/build checks follow this entry; record their actual outcomes below. Preview-only owned servers are stopped after UI verification.

### Known limitations

- This is an integrated React application shell with native React home/catalog and server-rendered specialist form fragments, not a claim that every specialist form now exists as a JSX component. Existing legal/evidence/consent content retains its truthful meaning.
- React supplies interaction continuity; it does not make scanning faster or establish a safety/accuracy guarantee. Build gzip figures are an asset-size estimate, not measured end-to-end network or scanner latency. OAuth/live providers and all 14 opt-in engine integrations were not exercised by this UI run.
- Formal assistive-technology conformance and exhaustive browser/device coverage remain separate. The test-only router is not deployable authentication and must remain opt-in loopback-only.
- Previously recorded Laravel 11 production-support concerns, the rejected public-data model, scheduler-dependent feedback expiry and unqualified live untrusted-browser worker remain unchanged. No public deployment or new isolation/accuracy completion claim is made.


### Final verification outcome

- Final production build succeeded: `public/build/amanlink.js` **241.33 kB**, Vite gzip estimate **74.70 kB**, build **2.87 s**. `npm test` finished with **39/39 passed**. The final PHP run above has zero failures/errors and 14 explicitly skipped live-engine cases.
- The actual QA server was stopped to exercise a real failed GET transition. The catalog stayed visible, a localized retry/dismiss error appeared, and no replacement result was invented. Screenshot: `output/react-ui/network-error.jpg`. Both owned preview servers were then stopped; normal startup remains `./start.ps1` followed by `http://localhost:8080`. The delivered browser tab preserves the reviewed home display; a new request needs normal startup.
- `graphify update . --no-cluster` succeeded locally without an LLM: **3,897 nodes / 8,005 edges**. Follow-up query found `ReactPresentation`, `TransitionCoordinator`, `Home`, `Catalog`, `App`, icons and lifecycle/navigation tests at their actual source locations. A source-path audit counted **568 indexed paths with zero prohibited private/runtime/dependency/upload/database/log/build/screenshot paths**. Root-normalization and unsupported/no-symbol notices remain; docs/images were not sent to a semantic indexing service. A final no-cluster refresh follows this append so the work-log completion itself is included in the refresh workflow.


## 2026-11-18 — Immediate language switching and in-page notifications

### Summary

- Queried the existing Graphify graph and read the React Studio completion entry. Added the design note before implementation: `docs/FAST_LANGUAGE_NOTIFICATIONS_DESIGN.md`.
- React home/catalog and persistent navigation/footer now switch from preloaded public Arabic/English dictionaries immediately. Preference persistence uses a small JSON response from the existing CSRF-protected language POST instead of an HTML redirect. `LocalePreference` serializes/coalesces rapid changes and reports/reverts failed persistence. No private translated page or scan result is prefetched or cached.
- Specialist fragments request their translated GET with a validated `X-AmanLink-Locale` header without awaiting preference persistence; the previous fragment retains an explicit language/direction until the real response arrives. Invalid locale headers leave the saved language in effect. Public legal pages honor the same validated presentation locale. No scan POST is resubmitted by switching language.
- The verified user's bell now opens an anchored React notification panel directly, without navigating to Family Circle. It displays actual existing family-alert metadata, loading/empty/unavailable/stale states, an explicit mark-all-read control and a separate older-alert/settings link. Opening the panel never marks alerts read. React renders member names as text; the existing notification-type/recipient/verified-account boundaries remain enforced.
- One persistent `NotificationFeed` handles immediate initial fetch and 3,000 ms start-to-start visible-page polling, adjusts for request duration, prevents overlapping client requests, pauses/aborts when hidden and clears data on sign-out. It respects rate limiting, has a finite five-second request timeout and makes failed refreshes explicit. The family inbox consumes this same feed; the legacy page adapter exits when the React panel is present, avoiding duplicate polling on navigation.
- The language and mark-read endpoints retain native redirect behavior for ordinary forms and add compact no-store JSON responses for React. Added a stable scan-type code to notification presentation so the check label can change locally with the language; no new scan verdict or notification content is fabricated.
- The QA router now uses a distinct session-cookie name so loopback preview requests do not replace the normal application's session cookie. Its synthetic account/database remain request-local and no production account/notification was created.

### Changed files

- New React modules: `laravel/resources/js/locale.mjs`, `notification-feed.mjs`, `notifications.jsx`; integrated in `resources/js/app.jsx` with bell/close icons in `icons.jsx`. Rebuilt `public/build/amanlink.js` and its Vite manifest.
- Presentation/endpoints: `laravel/app/Services/Web/ReactPresentation.php`, `app/Services/FamilyAlerts.php`, `app/Http/Middleware/ApplyWebLanguage.php`, `app/Http/Controllers/ExperienceController.php`, `FamilyController.php`, `LegalController.php`.
- Bilingual copy and presentation: `laravel/lang/ar/studio.php`, `lang/en/studio.php`, `lang/ar/family.php`, `lang/en/family.php`, `public/css/studio.css`, `public/js/family-alerts.js`, `resources/views/layouts/app.blade.php`.
- Tests: new `laravel/tests/Feature/FastInterfaceTest.php`, `tests/frontend/locale.test.mjs`, `notification-feed.test.mjs`; updated QA router and frontend README. Documentation: design note and this work-log entry. Existing unrelated working-tree changes remain intact.

### Tests and measurements

- `npm test` from `laravel/` — **53/53 tests passed**, including existing upload/Universal Scan/speech/privacy behavior and new immediate locale, delayed saving, rapid toggles, failure rollback, native browser receiver, poll cadence, no overlap, cancellation, malformed data, sign-out and rate-limit cases.
- Full PHPUnit with process-local `VIEW_COMPILED_PATH=storage/framework/views/phpunit-fast`: `php vendor/phpunit/phpunit/phpunit --colors=never --no-progress --log-junit storage/framework/testing/fast-interface-final.xml` — **309 cases: 295 passed, 14 skipped, zero failures/errors, 4,693 assertions**, 1:38.428 wall time / 120 MiB reported peak test memory. The 14 cases require explicit live-engine opt-in and were not run.
- After tightening invalid-header fallback, the relevant language/legal/interface suites were repeated: `php vendor/phpunit/phpunit/phpunit tests/Feature/FastInterfaceTest.php tests/Feature/ExperienceLevelTest.php tests/Feature/InterfaceAuditTest.php tests/Feature/LegalPagesTest.php --colors=never --no-progress` — **28 tests / 852 assertions passed**, 14.358 seconds. The initial targeted fast/family/React group also passed 16 tests / 223 assertions. These are overlapping subsets, not additional full-suite counts.
- The first broad run had a transient 500 while the fixed-name Vite bundle was being rebuilt during tests. The shared layout's bundle-version lookup now tolerates a temporarily missing build file and retains server-rendered fallback rather than raising a PHP rendering error. The final full run above was made with a stable build and passed. Browser QA found a native timer receiver error during the first implementation; default timer functions now call their browser global receiver through wrappers, covered by a regression test and a subsequent real successful poll.
- Final `npm run build` succeeded: **252.69 kB** bundle, **77.72 kB** Vite gzip estimate, **4.14 seconds**. Node remains build-time only. Syntax and whitespace checks passed, with existing Git line-ending conversion notices.
- Real browser locale commits observed **17.1 ms**, **9.5 ms** and **16.2 ms** from the language handler to React's DOM commit. English persistence was confirmed by reloading the normal app, and Arabic was restored. These are actual local DOM-update measurements, not a physical-paint, server or network latency guarantee. The measurement lives only in a DOM attribute and contains no user input.
- Real notification polling observations included **3,012 ms**, **3,000 ms** and **3,002 ms** between request starts. One QA response took **1,641 ms** because the isolated router migrates a fresh in-memory database per request; that is not an ordinary application's notification endpoint benchmark. The popup showed an actual empty inbox; no demonstration alert or scan result was inserted for the screenshot.
- Browser QA confirmed unchanged URL on bell activation, actual empty/loading panel states, Escape close, outside-coordinate click close, language persistence and responsive panel layout at an observed **469 px** width with document scroll width also **469 px**. A semantic locator outside-click probe was not used as proof; the final actual coordinate click and fresh observation confirmed `aria-expanded=false`.
- Screenshots: `output/react-ui/notifications-popover-ar.jpg`, `notifications-popover-mobile.jpg`, already excluded from Graphify by `output/react-ui/**`. They contain an explicitly synthetic QA account and an empty inbox, no uploaded input/private scan result. Restored the user's normal `http://127.0.0.1:8080/` tab in Arabic; stopped only the owned QA server, leaving the user's existing application server intact.
- PHP lint passed for changed controllers/presentation/middleware, and JavaScript syntax checks passed for the new standalone modules. Python unittest was not rerun because no engine code or algorithm changed. No external scan provider, live isolation worker, trained model or production deployment was exercised or modified.
- The local Graphify refresh/query follows this entry, without remote/LLM indexing, and its actual result is recorded below.

### Known limitations

- The instant local change applies to native React home/catalog and the persistent frame. Existing specialist Laravel fragments still need a real server response. A slow network or a busy single-process PHP development server can delay translated fragments, saving preferences or delivering notifications; no hard real-time or whole-site latency guarantee is claimed.
- Polling occurs while the document is visible; closed/background pages are not a device-push system. Slow requests do not overlap, so a request lasting longer than three seconds necessarily extends the effective interval. No notification data or language preference is written to localStorage/sessionStorage/page snapshots.
- Notification scope remains the existing consent-controlled, verified-account family safety alerts. Older history/connection management is a separate explicit link; the bell itself never navigates there. Opening the panel is read-only; read acknowledgement remains a deliberate user action.


### Local graph verification

- `graphify update . --no-cluster` completed without an LLM: **3,954 nodes / 8,111 edges**. It re-extracted 24 changed/new files. The existing Windows root-normalization and unsupported/no-symbol notices remain. Follow-up queries verify `NotificationFeed`, `LocalePreference`, `Notifications` and their tests at source locations.
- The final index source-path audit found no environment/runtime/dependency/upload/database/log/generated-bundle/UI-screenshot paths. The closing work-log append is followed by the final local refresh/query; no external indexing service is used.


## 2026-11-18 — Clearer Arabic and English interface wording

### Summary

- Queried the existing Graphify graph and reviewed the React/instant-language entries. Replaced vague landing/catalog slogans and metaphorical tool names with direct descriptions of the implemented tasks.
- Main Arabic headline: **«افحص ما يصلك. قبل أن تتفاعل معه.»**; corresponding English: **“Check what arrives. Before you respond.”** Tool names now use **«فحص الروابط / Link scan»**, **«تحليل الرسائل / Message analysis»**, **«فحص الملفات / File scan»**, **«بيانات تسجيل النطاق / Domain registration»**, **«تقييم المكالمات / Call assessment»** and similarly concrete names for the remaining tools.
- Revised the introduction, illustration captions, feature strip, navigation About label, usage steps, catalog introduction and closing/footer copy. Retained truthful evidence, privacy, external-consent and controlled-lab limitations. Recorded the editorial direction in `docs/INTERFACE_COPY_GUIDE.md`.
- The existing public translation dictionaries supply both server-rendered fallback and instant React switching, so the revised text is available in both paths after refreshing. No frontend rebuild is needed for these PHP-served dictionaries.

### Changed files

- `laravel/lang/ar/studio.php`, `laravel/lang/en/studio.php`.
- `laravel/tests/Feature/ReactExperienceTest.php`: rendered copy regression and recursive matching/nonempty bilingual dictionary-key contract.
- `laravel/tests/Feature/AuthenticationTest.php`, `ProductPassTest.php`: updated intended heading/tool-label expectations, preserving existing access and scanner assertions.
- `docs/INTERFACE_COPY_GUIDE.md`, this work log. Browser proof: `output/react-ui/home-copy-ar.jpg`, covered by the existing Graphify screenshot exclusion. Pre-existing working-tree changes remain intact.

### Tests and verification

- From `laravel/`, with process-local `VIEW_COMPILED_PATH=storage/framework/views/phpunit-copy`, ran `php vendor/phpunit/phpunit/phpunit tests/Feature/ReactExperienceTest.php tests/Feature/AuthenticationTest.php tests/Feature/ProductPassTest.php tests/Feature/FastInterfaceTest.php --colors=never --no-progress` — **39 tests / 712 assertions passed**, 19.947 seconds, 52 MiB reported test memory. Tests used the existing isolated in-memory database configuration.
- PHP syntax checks passed for both edited dictionaries. Targeted source searches confirmed the rejected slogans/metaphors were removed from the active Studio dictionaries; whitespace checks passed.
- Real browser review confirmed the new Arabic headline and functional labels, the corresponding English content, normal layout wrapping and immediate language switching. Restored the normal application tab in Arabic and saved a screenshot of the public home page, without scan inputs or private results.
- Full Laravel, JavaScript and Python suites were not repeated for this text-only change; affected Laravel presentation/auth/language checks above passed. JavaScript/CSS/engine implementation and dependency inputs did not change, so a new Vite build was unnecessary.
- `graphify update . --no-cluster` and a follow-up copy/translation query refresh the local code graph without remote/LLM indexing. Record the actual refresh outcome below.

### Known limitations

- The editorial pass covers the active Studio home/catalog/navigation/footer copy. Specialist evidence explanations and policy content retain their established meaning. The revised wording does not change scan capabilities or guarantee detection/safety.
- The browser review covers the available viewport and both languages; it is not an exhaustive device or assistive-technology audit. Existing provider, model and isolation limits remain as previously documented.


### Copy index verification

- Local `graphify update . --no-cluster` completed: **3,965 nodes / 8,124 edges**. The copy-guide/new rendered-copy and translation-key tests are queryable; the source-path audit found **zero prohibited paths**. Existing Windows root-normalization and unsupported/no-symbol notices remain. No remote or LLM indexing was used. The closing append is followed by the final local refresh/query.

## 2026-11-18 — Concise identity and reference-inspired home motion

### Summary

- Following the user's new steering, replaced the preceding headline with **«ثقتك تبدأ بالتحقّق.» / “Trust starts with a check.”**. Kept functional tool names and shortened the introduction. Used a separate descriptive document title. Read the relevant work-log entries and queried the existing Graphify Home/React presentation graph.
- Added staggered entrance, independent slow floating of the two layered panels, subtle orbit/star motion, an original drawn-line SVG flourish, section reveals and hover feedback. Composition follows the supplied Conceptzilla ProFinance reference; exact source animation timing was not inspectable and is not claimed to match. Design basis, accessibility reference and limits are recorded in `docs/HOME_MOTION_DESIGN.md`.
- CSS performs the motion. Intersection/visibility events pause decorative loops offscreen or in a hidden document; no JavaScript frame loop, library or additional service. Visible bilingual pause/resume, reduced-motion handling, observer-failure fallback, keyboard focus reveal and unmount cleanup keep the content usable. Printing shows all sections statically. Language changes retain the same Home instance and selected tool.

### Changed files

- `laravel/resources/js/home-motion.mjs`, `screens.jsx`, `icons.jsx`, `app.jsx`; `laravel/public/css/studio.css`; `laravel/public/build/amanlink.js` and its generated manifest.
- `laravel/lang/ar/studio.php`, `laravel/lang/en/studio.php`; `laravel/resources/views/home.blade.php`.
- `laravel/tests/frontend/home-motion.test.mjs`, `laravel/tests/Feature/ReactExperienceTest.php`, `AuthenticationTest.php`; the preceding copy pass also updated `ProductPassTest.php` expectations.
- `docs/HOME_MOTION_DESIGN.md`, `docs/INTERFACE_COPY_GUIDE.md`, this work log. Browser proof: `output/react-ui/home-motion-ar.jpg`, excluded from Graphify. Preserved pre-existing working-tree changes and the user's running application server.

### How to test / results

- From `laravel/`: `npm test` — **61/61 passed**, including eight new tests for visible/hidden/offscreen/manual/reduced-motion policy, section/focus reveal, unavailable/failing observer and cleanup.
- `npm run build` — passed (Vite 7.3.8, 27 modules, 2.12 seconds; JavaScript 255.41 kB / 78.58 kB gzip). These sizes do not establish a frame-rate guarantee.
- With process-local `VIEW_COMPILED_PATH=storage/framework/views/phpunit-motion`: `php vendor/phpunit/phpunit/phpunit --colors=never --no-progress --log-junit storage/framework/testing/home-motion-final.xml` — **311 tests, 5,000 assertions; 297 passed, 14 live-engine integration tests skipped**, 2m00.964s, reported memory 120 MiB. No failures. No engine code changed in this presentation task, so Python unittest was not rerun.
- Real browser review at observed widths **469px and 1265px** showed matching document/scroll widths (no horizontal overflow). Observed different panel transform matrices while running and identical matrices across separate observations while paused. Verified pause/resume, offscreen pause, section reveal, real tool selection, Arabic RTL / English LTR switching and selected-tool preservation. Saved the final Arabic desktop screenshot. To review manually, open `/`, switch languages, pause/resume, then scroll to the tools and back.
- Targeted `git diff --check` passed. Refresh local Graphify with `graphify update . --no-cluster`, query `attachHomeMotion`, and audit graph source paths after this entry; actual outcome recorded below.

### Known limitations

- This is adapted motion inspired by the reference composition, not a verified frame-for-frame reproduction. No broad-device frame-rate benchmark or exhaustive assistive-technology audit was performed; OS reduced-motion transitions, hidden-document handling and cleanup are covered by deterministic tests, with normal motion/pause/offscreen behavior checked in the browser.
- Animation is decorative and does not represent scan activity, results or new detection capabilities. Existing external-provider, isolation and model limits remain unchanged. Pause choice lasts for the current Home mount and is deliberately not persisted. Live-engine integration coverage remains skipped until the existing opt-in live environment is enabled.

### Motion index verification

- Local `graphify update . --no-cluster` completed with **3,982 nodes / 8,151 edges**. The follow-up `attachHomeMotion` query returned the Home import/call, controller functions and new lifecycle tests. Source-path audit: **zero prohibited paths**; motion source indexed. No remote/LLM indexing. Existing Windows root-normalization and unsupported/no-symbol notices remain. A final incremental refresh includes this closing record.

## 2026-11-18 — Result identity, explicit completion and full-width shell

### Summary

- Queried the existing ScanPresentation/evidence Graphify graph and reviewed the relevant work-log and experience-level design. The user requested concise result wording, proper icons and percentages, then explicitly clarified that they want both completion and safety assessment. During verification they prioritized removing the outer site margin; completed that correction as well.
- Shared result cards now use the charcoal/lime identity, native outlined SVG state icons, concise bilingual headings and scan-type captions. The no-warning heading is **«لا تحذيرات مرصودة / No warnings detected»**. Preserved explanations, evidence, recommended actions, speech, privacy and normal/expert parity. Incomplete checks have a distinct icon and remain explicitly incomplete; registration stays informational.
- Added request-only `ScanCompletion`: completion is completed explicitly reported stages / reported or requested stages, rounded to an integer, with the count, scope note and expandable stage list. Missing requested provider replies, contradictory completion metadata, unknown statuses and unavailable checks never count as successful. Historical metadata and absent primary-stage status do not get reconstructed percentages. QR aggregate status is not double-counted with nested provider records. A completed threat can have 100% completion while retaining its threat state.
- Safety assessment is separately labelled **«غير متاحة كنسبة / Percentage unavailable»** because the current rules/model outputs provide no calibrated safety probability. No policy weight or classification confidence is converted into an invented safety percentage. Added the design basis and limitations to `docs/RESULT_IDENTITY_DESIGN.md`.
- Removed the outer application frame: `#amanlink-app` now has width 100%, margin 0, outer radius 0 and minimum height 100vh. Body background is white; internal content/section spacing remains. This applies across desktop and mobile.

### Changed files

- `laravel/app/Services/Web/ScanCompletion.php`, `ScanPresentation.php`.
- `laravel/resources/views/components/experience-result.blade.php`, `icon.blade.php`; `laravel/public/css/studio.css`.
- `laravel/lang/ar/experience.php`, `laravel/lang/en/experience.php`.
- `laravel/tests/Feature/ResultIdentityTest.php`, `AuthenticationTest.php`; `laravel/tests/frontend/preview-router.php` now optionally seeds a random process-local QA CSRF token into its fresh array session so real form submissions retain normal CSRF validation without persistent input/session storage.
- `docs/RESULT_IDENTITY_DESIGN.md`, this work log. Browser proofs in excluded `output/react-ui/`: `result-identity-en.jpg` (real result card, captured before the later outer-shell correction), `home-edge-to-edge-ar.jpg` (final shell). Preserved unrelated existing changes and the normal application/engine services.

### How to test / results

- From `laravel/`, process-local `VIEW_COMPILED_PATH=storage/framework/views/phpunit-result`: `php vendor/phpunit/phpunit/phpunit --colors=never --no-progress --log-junit storage/framework/testing/result-identity-final.xml` — **317 tests / 5,090 assertions; 303 passed, 14 existing live-engine integration tests skipped**, no failures; 1m37.930s, reported memory 120 MiB.
- After final shell/copy styling, `php vendor/phpunit/phpunit/phpunit tests/Feature/UiDesignTest.php tests/Feature/ResultIdentityTest.php --colors=never --no-progress` — **17 tests / 678 assertions passed**, 13.736s, 46 MiB. The six new result tests cover true/missing/unknown/contradictory provider completion, historical/absent fields, completed threats, distinct bilingual icons, same-result modes, scan-specific status vocabulary and untrusted labels. Initial test-helper naming and schema setup errors were corrected before these passing runs.
- `git diff --check` passed for the touched tracked result files (only existing Windows line-ending notices). No JavaScript/engine implementation or dependency changed in this task, so Vite, JavaScript suites and Python unittest were not repeated; PHP-served Blade/translations and versioned public CSS take effect without rebuilding the React artifact.
- Real local link scans through the isolated loopback QA account (fresh in-memory database per request, no synthetic scan response, external providers left unchecked) rendered the new Arabic and English result cards, an actually completed reported primary stage, separate unavailable safety percentage and expandable completion details. QA account/session data stayed separate from the normal application. The temporary QA tab/server was closed/stopped after review; the user's existing services remain running.
- Final normal-page browser inspection at **1265px and 469px**: application x=0, computed margin=0px and outer radius=0px; shell widths matched viewport within subpixel rounding, document scroll widths matched viewport (no horizontal overflow). Restored the normal tabs in Arabic and retained the desktop page. Manually refresh `/` to review the full-width shell; submit an explicit local link check to review the new result card and completion details.
- Local `graphify update . --no-cluster` completed: **4,010 nodes / 8,192 edges**. Source-path audit found **zero prohibited paths** and confirmed the new `ScanCompletion` service is indexed; follow-up query targets that feature. No remote/LLM indexing. Existing Windows root-normalization and unsupported/no-symbol notices remain.

### Known limitations

- Completion measures the explicit returned stages, not every possible security test, maliciousness, accuracy or probability of safety. Primary analyses with only aggregate availability count as one stage; no finer-grained coverage is invented. Numeric safety assessment remains unavailable until a real calibrated calculation and evaluation exist. Original verdict values and evidence semantics are unchanged.
- The full suite's 14 live-engine integration tests require the existing explicit `AMANLINK_LIVE_ENGINE=1` opt-in. The actual local browser scans above are a narrower smoke check. Browser result review covered the available desktop viewport; shell geometry was checked at desktop and narrow widths. This is not an exhaustive device/accessibility audit.

## 2026-11-18 — Video-inspired cyber field and local typography

### Summary

- Queried the existing Home/motion Graphify graph and read the relevant work-log entries. Reviewed eight frames from the user's 14.03-second DOTDNA reference video (1600×1200, 30fps), treating its content as visual reference only. The original remains in Downloads; review frames are under excluded `output/react-ui/video-reference/`. Located the corresponding Levi Wilson / QClay creator page, which does not identify the font. Current design basis is `docs/CYBER_BACKGROUND_DESIGN.md`; the previous motion note now points to this later direction.
- Replaced the previous lime hero/layered mockups with a centered dark home, light typography, green paths/glows and original decorative QR/link/shield shapes. In an 18-second sequence the QR assembles, receives a light sweep, moves inward and fades; link and shield motifs follow. All decoration is noninteractive, hidden from accessibility semantics and has no encoded QR destination, scan outcome or automatic navigation. The actual four-tool dock retains explicit selection and navigation. Extended the dark palette through the home sections while retaining the user's full-width, zero-outer-margin shell.
- Reused the existing event-driven motion policy. CSS controls the fixed SVG artwork (279 descendants observed), two aura layers and four dash trails; no JS frame/pointer loop, WebGL, animation dependency or extra service. All continuous motion pauses with the visible control, offscreen and in hidden documents. Reduced motion uses a static arrangement. Dash trails require painting; no claim of compositor-only animation or a measured universal frame rate.
- Self-hosted licensed variable **Inter** Latin and **Noto Sans Arabic** Arabic WOFF2 subsets, preloaded together for language switching. Actual files: 48,052 and 132,412 bytes (180,464 bytes combined). Kept both OFL licenses. The typefaces are a close visual interpretation; the original video's exact font remains unverified. RTL/LTR, tool selection and paused state survive language changes.

### Changed files

- `laravel/resources/js/cyber-backdrop.jsx`, `cyber-geometry.mjs`, `screens.jsx` (functional ToolDock); generated `laravel/public/build/amanlink.js` and manifest.
- `laravel/public/css/cyber.css` (11,602 bytes at final check); `laravel/resources/views/layouts/app.blade.php`, `home.blade.php` (same dark fallback shell, descriptive content remains without JavaScript).
- `laravel/public/fonts/Inter-Latin.woff2`, `NotoSansArabic-Arabic.woff2`, `OFL-inter.txt`, `OFL-notosansarabic.txt`. Official font source and license directories are linked from the design note; no runtime Google Fonts requests.
- `laravel/tests/Feature/ReactExperienceTest.php`: real WOFF2 signatures, license presence, finite asset budgets, local preloads/stylesheet and both-language home render contract.
- `docs/CYBER_BACKGROUND_DESIGN.md`, `docs/HOME_MOTION_DESIGN.md`, this log. Browser proof: excluded `output/react-ui/cyber-home-ar.jpg`.

### How to test / results

- From `laravel/`, `npm test` — **61/61 passed**, including the existing eight visibility/manual-pause/reduced-motion/fallback/focus/cleanup tests, language lifecycle, navigation and notification polling regressions.
- `npm run build` — final build passed, **29 modules, 7.28s; 257.88 kB / 79.49 kB gzip**. The previous built version was 255.41 / 78.58 kB; measured JavaScript growth is small, with no added package/dependency. Node remains build-only.
- With process-local `VIEW_COMPILED_PATH=storage/framework/views/phpunit-cyber`, `php vendor/phpunit/phpunit/phpunit --colors=never --no-progress --log-junit storage/framework/testing/cyber-home-final.xml` — **318 tests / 5,114 assertions; 304 passed, 14 existing opt-in live-engine integration tests skipped**, no failures; 3m14.488s, reported memory 120 MiB. No engine implementation changed, so Python unittest was not rerun. Final `php vendor/phpunit/phpunit/phpunit tests/Feature/UiDesignTest.php tests/Feature/ReactExperienceTest.php --colors=never --no-progress` — **17 tests / 981 assertions passed**, 8.616s, 46 MiB.
- Real browser review at **1265px and 469px** showed no horizontal document overflow and retained x=0 / margin=0 for the outer shell. Observed running QR and later shield phases, identical paused shield opacity/transform across separate calls, paused trail state, offscreen pause, preserved QR tool selection and pause state after Arabic→English switch, Inter weight 350 / Noto Sans Arabic weight 400. Scene inspection found **279 descendants, zero links/buttons/inputs/iframes/images/foreignObjects**, with `aria-hidden=true`; old layered mockup nodes were absent. Mobile QR placement was adjusted to remain partly visible at the edge without taking pointer events.
- The final lower-section margin-specificity correction was made after inspection found the RTL sections right-aligned inside their reduced width. A subsequent CUA recheck hit a browser-service timeout and reset; do not claim that final recheck or mobile-menu review completed. The saved hero screenshot and earlier motion/font/overflow observations are actual browser captures. Automated relevant checks cover the final source. Existing application services were left running; no test server, external provider or real user scan was invoked for this visual task.
- Targeted `git diff --check` passed. To review manually, refresh `/`, watch the shape sequence, pause/resume, switch language and choose a tool; scroll down and back to verify that decoration stops while out of view. Runtime font files are served locally.
- Local `graphify update . --no-cluster` completed: **4,029 nodes / 8,217 edges**. The new cyber background is indexed; source-path audit found **zero prohibited/video/review artifact paths**. Follow-up query targets `CyberBackdrop`. No remote/LLM indexing; existing Windows root-normalization and unsupported/no-symbol notices remain.

### Known limitations

- The original font and particle implementation are not supplied. This is original native SVG/CSS artwork matching the video's direction, not a verified exact reproduction of its proprietary font/3D particles. The illustrative QR has no destination; functional QR scanning remains the existing explicitly invoked tool.
- No broad-device frame-rate benchmark or exhaustive assistive-technology test was performed. Font swaps are local/preloaded but still depend on browser/font loading. The 14 live-engine integration cases remain opt-in; this presentation-only task does not change detection, consent, provider availability or guarantees. The final browser-service timeout limits visual verification of the last layout-only correction, as noted above.


## 2026-11-18 — Interior cyber identity, sequential page review

### Summary

- Continued from the existing Graphify graph/work-log and wrote `docs/CYBER_INTERIOR_DESIGN.md` before implementation. Extended the established dark cyber identity to the catalog, each scan/tool form, results, account/family, help/learning, legal reading, administration/evaluation, errors and offline shell. The design note contains the actual per-page browser review ledger and explicit limits.
- Added presentation-only allowlisted route identities and a small decorative SVG header with the relevant tool icon. Reused the existing visibility/reduced-motion/manual-pause controller; shared the pause choice across React navigation and locale replacement. No new dependency, frame loop, service, scanner behavior, provider consent or access boundary.
- Reviewed pages sequentially and corrected section-grid spacing, fields/consent, long headings, semantic colors and offline contrast. Model dataset uploads now reuse the existing file picker and state the actual 12 MiB server limit. Updated the about-project architecture copy in both languages. Static offline caching includes the new CSS/fonts only; private HTML/API requests remain uncached.

### Changed files

- `laravel/app/Services/Web/PageIdentity.php`, `ReactPresentation.php`; `laravel/resources/js/page-atmosphere.jsx`, `app.jsx`, `screens.jsx`, `home-motion.mjs`, `icons.jsx`; generated `laravel/public/build/amanlink.js` and manifest.
- `laravel/public/css/interior.css`; `laravel/resources/views/layouts/app.blade.php`, `errors/friendly.blade.php`, `smart/result.blade.php`, `evaluation/models.blade.php`; `laravel/public/offline.html`, `service-worker.js`, `manifest.webmanifest`.
- `laravel/lang/{ar,en}/detection.php`, `legal.php`; `laravel/tests/Feature/CyberInteriorTest.php`, `InterfaceAuditTest.php`, `UiDesignTest.php`; frontend motion tests, browser legal-public-shell tests and isolated `tests/frontend/preview-router.php`.
- `docs/CYBER_INTERIOR_DESIGN.md`, this log and local Graphify outputs. Excluded browser proofs/geometry in `output/react-ui/`, including `interior-call-ar.jpg`. Preserved unrelated pre-existing changes.

### How to test / results

- From `laravel/`, process-local `VIEW_COMPILED_PATH=storage/framework/views/phpunit-interior`: `php vendor/phpunit/phpunit/phpunit --colors=never --no-progress --log-junit storage/framework/testing/cyber-interior-final.xml` — **320 tests / 5,358 assertions; 306 passed, 14 existing opt-in live-engine tests skipped**, no failures; 4m03.817s, 122 MiB.
- After the file-picker/legal refinements: `php vendor/phpunit/phpunit/phpunit tests/Feature/InterfaceAuditTest.php tests/Feature/UiDesignTest.php tests/Feature/CyberInteriorTest.php tests/Feature/LegalPagesTest.php tests/Feature/DetectionRegistryTest.php --colors=never --no-progress` — **34 tests / 1,559 assertions passed**, 38.162s, 52 MiB. The initial route-audit assumption about `/scan/sms` was corrected to its intentional redirect to `/message`.
- `npm test` — **63/63 passed** (3.752s), including initial pause, replacement-scene pause, visibility/reduced-motion/cleanup, navigation, locale and notification lifecycle regressions. `npm run build` — **30 modules, 260.57 kB / 80.11 kB gzip**, 7.13s; no new dependencies. No engine implementation changed, so Python unittest was not rerun.
- Actual Arabic browser review covered every route listed in the design note at 1265px. Narrow 469px message/menu/popup review and desktop English native-page review were also performed. Measured pages had matching document/viewport widths. The normal `/call` page switched English/Arabic without a preference-save alert and preserved manual pause. Its translated form content still needs a GET; instant complete native-page translation is not claimed.
- One explicit local QA link scan used the real local engine, with external checks unchecked. No fabricated verdicts or populated private records were used. The preview account/admin role was opt-in, loopback/CLI-only and request-local with SQLite in memory, separate cookies and real CSRF validation. The owned preview server was stopped; existing normal application/engine services were retained.
- Manual review: refresh `/scan`, visit the tools/account/help pages, switch language, pause/resume motion, scroll away from the header and inspect the mobile menu/popover. Forms, evidence and consent controls remain stationary. Graphify indexing status is recorded below.

### Known limitations

- The 14 live-engine integration tests require explicit `AMANLINK_LIVE_ENGINE=1`; they were skipped in the suite. Populated historical/admin report states use PHP render coverage rather than invented browser data. No universal device/frame-rate or exhaustive assistive-technology claim; original reference font remains unverified.
- The isolated fresh-per-request QA harness showed a notification connection error and one language-preference save error. The normal application's language switch succeeded; no fake notification was substituted. The final model-picker/error-badge browser recheck and temporary-tab cleanup could not be confirmed because the browser service timed out. Their relevant automated checks passed. The owned preview server was stopped, so an uncleared QA tab may show an unavailable page.

- Final palette/shell recheck: `php vendor/phpunit/phpunit/phpunit tests/Feature/CyberInteriorTest.php tests/Feature/UiDesignTest.php --colors=never --no-progress` — **13 tests / 624 assertions passed**, 10.027s, 46 MiB. Targeted `git diff --check` passed (ordinary Windows line-ending notice only). The observed popup revealed a low-contrast close icon/footer inherited from the earlier light theme; explicit dark close-button and light footer-link colors were corrected afterward and are included in the final CSS. Final browser confirmation remains limited by the service timeout described above.

- After the popup color correction, `php vendor/phpunit/phpunit/phpunit tests/Feature/CyberInteriorTest.php --colors=never --no-progress` — **2 tests / 36 assertions passed**, 1.964s, 26 MiB.
- Local `graphify update . --no-cluster` completed: **4,056 nodes / 8,257 edges**. Follow-up `graphify query PageAtmosphere --budget 900` found the component, App integration, shared motion controller and lifecycle tests. Source-path audit: **zero prohibited paths**; both PageIdentity and PageAtmosphere indexed. No remote/LLM indexing. Existing Windows root-normalization/no-symbol notices remain. This entry spans the local midnight into 2026-11-19; feature work began on 2026-11-18.


## 2026-11-19 — Screenshot-inspired result panels and state-specific shield scenes

### Summary

- Queried the existing ScanPresentation Graphify graph and relevant work-log entries; reviewed the user's attached three-state screenshot as a visual reference only. Wrote `docs/RESULT_SCENE_DESIGN.md` before implementation. Adopted its hierarchy: state badge/title and shield, completion/observed-assessment pair, recommended next action and expandable reasons/advice/expert disclosures. Preserved AmanLink's dark identity and local fonts.
- Added shared server-rendered `result-hero`/`result-scene` components: green check for no warnings observed, amber exclamation for caution, red cross for potential threat, distinct incomplete and blue informational states. SVG gradients/rings/shield motion use CSS and the existing event-driven visibility/reduced-motion policy, with a translated pause/resume control. No new frame loop, library, external request, scanner or fake result. No blinking/shaking/sound. Artwork is decorative, pointer-inert and hidden from accessibility semantics.
- Integrated the panel into individual scans, message, universal, controlled lab, call assessment, saved normal/expert reports, image metadata and redirect observations. Preserved per-tool evidence, privacy/consent, provenance, provider availability and expert-only boundaries. Information-only tools never get a green safety verdict. Counts remain based on actual stages; the call's explicit analysis_status now counts as one primary questionnaire-analysis stage. Original verdict values and API scan DTOs are unchanged; missing/historical coverage and all safety percentages remain explicitly unavailable.
- Reused one controller per result, disposed on navigation/replacement; image AJAX reports signal insertion/reset to the React owner. Manual pause survives React navigation and language replacement. Native fallback is static/readable, and print uses a light palette. Avoided a duplicate H1 in controlled-lab results by using a nested H2.

### Changed files

- New `laravel/resources/views/components/result-hero.blade.php`, `result-scene.blade.php`; `components/experience-result.blade.php`, `icon.blade.php`; `smart/result.blade.php`, `fraud/result.blade.php`, `privacy/image-result.blade.php`, `scan/redirects.blade.php`, `scan/controlled-lab.blade.php`, `cases/show.blade.php`, `layouts/app.blade.php`.
- New `laravel/public/css/result.css` (11,443 bytes), `resources/js/result-motion.mjs`; `resources/js/app.jsx`, `public/js/image-privacy.js`; generated `public/build/amanlink.js` and manifest. No package/dependency changes.
- New `laravel/app/Services/Web/ObservationPresentation.php`; `ScanPresentation.php`, `ScanCompletion.php`, `ImagePrivacyPresentation.php`; `app/Http/Controllers/CallController.php`, `RedirectAnalysisController.php`, `CaseController.php` (presentation orchestration only).
- New `laravel/lang/{ar,en}/result_design.php`; new `tests/Feature/ResultSceneTest.php`, `tests/frontend/result-motion.test.mjs`; updated `LocalAntiFraudTest.php`, `RedirectAnalysisTest.php`, `ImagePrivacyTest.php`, `UiDesignTest.php`. Existing privacy and mode-parity tests retained.
- `docs/RESULT_SCENE_DESIGN.md`, this log and local graph outputs. Actual browser proof in excluded `output/react-ui/result-scene-threat-ar.jpg`. Preserved unrelated pre-existing changes; no environment/secret/engine/persistence configuration changes.

### How to test / results

- From `laravel/`, process-local `VIEW_COMPILED_PATH=storage/framework/views/phpunit-interior`: `php vendor/phpunit/phpunit/phpunit --colors=never --no-progress --log-junit storage/framework/testing/result-scene-final.xml` — **323 tests / 5,585 assertions; 309 passed, 14 existing opt-in live-engine integration cases skipped**, no failures; 4m34.393s, 120 MiB. Earlier runs exposed old source-audit markup assumptions; retained the result-icon hook and updated the universal audit to follow the shared component before this passing run.
- Final targeted call-stage/presentation checks: `php vendor/phpunit/phpunit/phpunit tests/Feature/ResultSceneTest.php tests/Feature/ResultIdentityTest.php tests/Feature/LocalAntiFraudTest.php tests/Feature/UiDesignTest.php --colors=never --no-progress` — **25 tests / 941 assertions passed**, 24.350s, 50 MiB. Covers bilingual tool/state rendering, actual-stage vs safety semantics, incomplete/historical/information states, escaping, privacy and unchanged result data.
- `npm test` — **66/66 passed**, 2.530s, including new result visibility/manual pause/translated labels/reduced-motion/static fallback/replacement/disposal tests and existing locale/navigation/privacy/notification regressions. `npm run build` — **31 modules, 261.52 kB / 80.39 kB gzip**, 15.78s. Actual JS file is 261,515 bytes, approximately 941 bytes above the prior build. No engine implementation changed; Python unittest was not rerun. Targeted `git diff --check` passed (ordinary Windows line-ending notices only).
- Actual isolated loopback QA link scan, external providers unchecked: no_warning, green shield, 100% of one reported stage and unavailable safety percentage, returned local evidence, working evidence disclosure. Browser measured document/viewport 1265px, no horizontal overflow; manual pause set controller and CSS animation to paused, zero interactive elements in decorative artwork.
- Actual local-engine questionnaire review inputs (bank claim + OTP request + urgency; no real credentials/contact/money loss) returned potential_threat, red shield and actual questionnaire evidence/advice. Saved screenshot was captured before adding questionnaire stage completion, so it shows the then-unavailable completion. The final calculation is verified in tests; the capture is not relabelled as a final coverage proof. QA account/database/session remained isolated and request-local; no fabricated responses or persistent raw inputs were used.
- To review manually, refresh the application and submit an explicit local check with external permission left unchecked. Inspect the result badge/shield, completion details, recommendation and reasons; pause/resume the scene, scroll it out of view, test Arabic/English and reduced motion. Review information-only tools with actual explicit inputs/consent. The same scan result feeds normal/expert views; changing view does not run a scan.

### Known limitations

- The reference's absolute safe/confirmed-malicious wording and implied calibrated risk levels were intentionally not adopted. Colors and shields reflect actual permitted verdicts, not a guarantee of protection, compromise or safety. Completion measures reported stages only. Image/redirect observations without counted stages stay percentage-unavailable.
- The full suite's 14 integration cases still require explicit AMANLINK_LIVE_ENGINE=1; real browser smoke checks above are narrower. No broad-device frame-rate or exhaustive assistive-technology audit. Browser-service timeouts prevented completing final narrow result/locale visual checks and confirming cleanup of the last temporary tab. Viewport reset completed before that cleanup timeout. The owned preview server was stopped; normal application/engine services were retained.

- After the final controlled-lab heading correction: `php vendor/phpunit/phpunit/phpunit tests/Feature/ControlledLabTest.php tests/Feature/ResultSceneTest.php --colors=never --no-progress` — **7 tests / 252 assertions passed**, 23.071s, 48 MiB. Graph refresh/query status follows below.

- Final all-tool audit also covered inline password-exposure and local phone-report results: added inert shared templates via PasswordExposurePresentation (empty summaries, no invented completion), revealed only after a validated real browser range response; contradictory/missing counts stay inconclusive. Actual matched exposure uses the red scene, no positive match the green scene with its existing limited-scope wording. Consent, five-character range requests and non-persistence remain unchanged; page replacement clears inline result state and ignores late replies. Phone-report counts use an informational shared panel, never an accusation or safety verdict. Additional paths: `scan/breach.blade.php`, `safety/phone.blade.php`, `SafetyController.php`, `public/js/password-exposure.mjs`, its browser tests and `PasswordExposurePresentation.php`. Initial hidden templates no longer suppress the entry-page atmosphere because React detects rendered result nodes rather than searching HTML text.
- Latest `npm test`: **67/67 passed**, 2.466s; latest build **31 modules, 261.54 kB / 80.40 kB gzip**, 7.69s. No external password request was made during QA; these paths use automated coverage only. Initial targeted command referenced two nonexistent test filenames; corrected to the existing BreachPrivacyTest/ProductPassTest suites. Full-suite counts above precede this final inline-display addition; final targeted results are appended below.
- User reported Google redirect_uri_mismatch through ngrok. Read only the configured Google callback (never secrets): `https://broadband-reappear-pout.ngrok-free.dev/auth/google/callback`. Project configuration already matches the supplied ngrok origin. Google Cloud's registered redirect URI/client identity has not been inspected or changed; user was given the exact Authorized redirect URIs entry and asked to use the matching web client. No .env, APP_KEY, engine secret, TLS or OAuth state changes. Primary reference: https://developers.google.com/identity/protocols/oauth2/web-server#authorization-errors-redirect-uri-mismatch . This diagnosis does not claim a successfully completed Google login.

- Final inline-result targeted command: `php vendor/phpunit/phpunit/phpunit tests/Feature/ResultSceneTest.php tests/Feature/BreachPrivacyTest.php tests/Feature/ProductPassTest.php --colors=never --no-progress` — **21 tests / 411 assertions passed**, 1m25.235s, 52 MiB. Latest targeted diff check passed. Local `graphify update . --no-cluster`: **4,096 nodes / 8,298 edges**; follow-up queries located attachResultMotion integration/tests and PasswordExposurePresentation. Source-path audit: **zero prohibited paths**, no remote/LLM indexing. Existing Windows root/no-symbol notices remain.
- User screenshot confirms the exact ngrok callback is entered in Authorized redirect URIs. Save completion, matching OAuth client and an actual successful login are not verified. Advised Save and a fresh login from the website; if the error continues, compare the actual Google error redirect_uri/client rather than weakening state/TLS checks.

## 2026-11-19 — Actual ngrok OAuth callback diagnosis and runtime repair

- The user still received mismatch after showing the correct Cloud URI. A no-follow HTTP GET of the actual ngrok /auth/google response established that the running web process sent http://localhost:8080/auth/google/callback, despite the separate CLI configuration reading the ngrok callback. The earlier configuration-only inference was insufficient; actual running-request evidence corrected it. No OAuth state, cookies, secrets or authorization codes were printed/persisted.
- Verified the PHP listener/router and artisan serve process identities before stopping only those web processes. Restarted the web server with GOOGLE_REDIRECT_URI and APP_URL set to the supplied ngrok URLs in process memory, retaining the project upload ini configuration. Did not edit .env/keys, disable TLS/state, modify Google Cloud, or stop the engine/cleanup scheduler. New parent web PID 17976 is intentionally running as the user service. No application code change was needed for OAuth.
- Read-only no-follow verification through the public ngrok /auth/google: HTTP 302 to accounts.google.com; redirect_uri exactly https://broadband-reappear-pout.ngrok-free.dev/auth/google/callback. Local /up returned 200. These checks verify the repaired request, not a completed user Google login. Start a fresh login on the website. Process-only overrides last for that server run; if the tunnel URL changes, keep the configured callback and Google registration aligned.


## 2026-11-19 — Dedicated login, isolated tester sessions and split animated entry

### Summary

- Queried the existing authentication graph and relevant work-log. Wrote `docs/LOGIN_TESTER_DESIGN.md` before implementing the requested entry page and lecturer/student tester option. All guest entry links and protected-resource redirects now lead to `/login`; opening it neither starts OAuth nor creates a user. An explicit Google button retains the real Google create/sign-in flow, state and TLS validation.
- Incorporated the user's later Havenix split reference: compact light sign-in column and large shaped dark green illustration panel, with the established local fonts and green identity. Replaced the photo with original native SVG shield/portal, QR, link, message and orbital artwork. No image dependency, JavaScript frame loop or fabricated security result; visible bilingual copy identifies it as illustration. Reused pause, offscreen/hidden-tab/reduced-motion control. Both directions and narrow single-column layout are implemented.
- Tester entry is a CSRF-protected, rate-limited POST with an explicit terms/privacy/disposable-data acknowledgment. Each session gets its own generated invalid-domain identity, unverified provider=tester, no remember-me, two-hour lifetime and ten standard scan credits. Uses the existing real scanners, quota/consent/resource policies and owned temporary history. A session-owner guard denies reuse from another session; direct requests to admin, family, cases, training feedback, contributions and account export/reauthentication are denied. Result case/feedback forms and inappropriate account links are hidden for testers. External checks remain separately opt-in.
- Logout/expiry removes the disposable user and dependent metadata; normal users are excluded. `testers:prune` processes at most 100 expired accounts per scheduled run every five minutes (Asia/Amman), and new entry prunes at most ten. Abandoned cleanup depends on the existing scheduler, not an added service. Entry limits: 60/hour/IP and 3/minute/session; shared classroom IPs can reach this limit.
- Restricted the old shared local development helper to loopback host and client addresses, so a public tunnel cannot use it to bypass the isolated tester entry. Normal OAuth and local development behavior otherwise retained. No .env/key changes, dependency installation, database migration or engine implementation changes.

### Changed files

- New `laravel/app/Http/Controllers/LoginController.php`, `app/Http/Middleware/TesterSession.php`, `app/Services/Web/TesterAccess.php`; updated `bootstrap/app.php`, `routes/web.php`, `routes/console.php`, `Providers/SafetyServiceProvider.php`, `Auth/SocialiteController.php` (tester logout / remote dev-helper guard).
- New `resources/views/auth/login.blade.php`, `auth/tester-limited.blade.php`, `components/login-scene.blade.php`, `public/css/access.css`, `lang/{ar,en}/access.php`; updated `layouts/app.blade.php`, `home.blade.php`, `legal/page.blade.php`, `components/smart-entry.blade.php`, `save-case.blade.php`, `scan-feedback.blade.php`.
- `Services/Web/ReactPresentation.php`, `PageIdentity.php`; `resources/js/app.jsx`, `locale.mjs`, `result-motion.mjs`; generated `public/build/amanlink.js` and manifest. Added public access translations and stable keyed account-label localization so omitted tester links do not shift labels.
- New `tests/Feature/LoginEntryTest.php`; updated auth/protected-guest redirect expectations in `AuthenticationTest.php`, `DataRightsTest.php`, `ExperienceLevelTest.php`, `ProfileTest.php`, `ReactExperienceTest.php`, `RedirectAnalysisTest.php`, `ControlledLabTest.php`, `ProductPassTest.php`; `FastInterfaceTest.php` recognizes the new public access dictionary. New frontend locale/custom-scene regressions in `locale.test.mjs`, `result-motion.test.mjs`.
- `docs/LOGIN_TESTER_DESIGN.md`, this log and graph outputs. Browser proof in excluded `output/react-ui/login-split-en.jpg` (actual final English capture, despite the initial save name being Arabic). Preserved unrelated existing changes and user services.

### How to test / results

- From `laravel/`, process-local `VIEW_COMPILED_PATH=storage/framework/views/phpunit-interior`: `php vendor/phpunit/phpunit/phpunit --colors=never --no-progress --log-junit storage/framework/testing/login-tester-final.xml` — **332 tests / 5,761 assertions; 318 passed and 14 existing opt-in live-engine cases skipped**, no failures; 2m43.233s, 122 MiB. Initial failures exposed repeat-entry middleware ordering, a public-dictionary audit expectation, and a rate-limit test lacking a persistent client cookie; corrected before the passing run.
- After the last legacy-dev-helper restriction: `php vendor/phpunit/phpunit/phpunit tests/Feature/LoginEntryTest.php tests/Feature/AuthenticationTest.php --colors=never --no-progress` — **27 tests / 337 assertions passed**, 24.917s, 52 MiB. Final login-only run after text contrast refinement: `php vendor/phpunit/phpunit/phpunit tests/Feature/LoginEntryTest.php --colors=never --no-progress` — **10 tests / 154 assertions passed**, 21.702s, 50 MiB. Covers real CSRF rejection, no-account-on-GET, disclosure, separate identities, ownership, permissions, unchanged real pipeline/external consent, quota, expiry, metadata deletion, normal-account survival, entry throttling and blocking remote shared developer access.
- Latest `npm test` — **69/69 passed**, 6.206s; custom login observer, lifecycle/static fallback, keyed tester menu translations and all existing regressions. `npm run build` — **31 modules, 262.07 kB / 80.52 kB gzip**, 3.80s. No engine changes; Python unittest not rerun. Targeted `git diff --check` passed (ordinary Windows line-ending notices only).
- Actual public-page browser review showed the final Arabic RTL and English LTR layout; document/viewport widths both 1265px. At the narrow viewport: document/scroll widths **375px**, frame 343.2px, form/art 309.6px, one grid column, no horizontal overflow. The narrow screenshot renderer itself appeared scaled, so the responsive claim is based on actual measured DOM geometry, not that image. Reset the temporary viewport afterward.
- Observed actual motion=playing and pause control setting both controller/CSS animation to paused. Artwork contains zero interactive elements; consent stayed unchecked. No provider button was pressed, legal acknowledgment accepted, real tester account created, external scanner invoked or protected user data inspected in browser QA. Saved the actual split-page screenshot and closed the temporary preview tab.
- Manual review: open `/login` (or the current ngrok `/login`), switch language, pause/resume artwork, inspect the Google button and tester disclosure. A user may explicitly accept the notice and choose tester entry to review actual tools; leaving/end-trial deletes that disposable account's data. Run `php artisan testers:prune` or the existing scheduler to remove expired abandoned trials. It never targets normal accounts.

### Known limitations

- No universal frame-rate or exhaustive accessibility/device audit. The reference supplies layout direction; native SVG is an original interpretation. Google remains the actual personal-account creation mechanism; there are no nonfunctional email/password fields.
- Temporary session lifetime/credit budget, restricted features and scheduler-dependent abandoned cleanup are intentional and disclosed. Rate limits do not establish identity or prevent every distributed abuse pattern. Public tool limits and actual provider availability remain as implemented; no new safety guarantee or bypass.
- During final local browser review a language-preference save failed and a reload returned English, even though both localized page GETs rendered correctly. Subsequent local and public HTTP readiness checks timed out. After closing the preview, verified and restarted only the owned artisan/web worker (retaining the prior ngrok callback/upload overrides); new web parent PID **14468** intentionally remains the user service. The engine and cleanup scheduler were left running. Additional post-restart HTTP checks are recorded below; do not claim successful persistence until verified. No TLS/cookie/OAuth protections were weakened to work around the preview issue.

- Post-restart actual checks succeeded: local /up **200**, public ngrok /login **200**, independent HTTPS visitor received Secure cookies; CSRF-protected /language returned **200 / ar**, and a fresh /login GET retained **ar**. A tester POST without disclosure returned **302 back to /login**, creating no trial account. This verifies actual HTTPS locale persistence and rejected entry, not a completed real tester/Google login. The earlier local HTTP preview cannot be treated as a Secure-cookie persistence check. No cookie flags or TLS settings were changed.

- Local `graphify update . --no-cluster` completed: **4,151 nodes / 8,369 edges**; source-path audit found **0 prohibited paths** and confirmed TesterAccess/LoginController sources. Follow-up query targets TesterAccess. No remote/LLM indexing; existing Windows normalization/no-symbol notices remain. Final incremental refresh includes this closing record.


## 2026-11-19 — Measured runtime/navigation performance recovery

### Summary

- User reported minute-long navigation and Chrome audit performance 50 / FCP 1.5s / LCP 1.6s / TBT 1,800ms / Speed Index 6.7s. Queried project context and wrote `docs/PERFORMANCE_RECOVERY_DESIGN.md`; separated server, transport and rendering measurements rather than assuming React or extensions were the cause. User confirmed ngrok/Chrome auditing; exact route remains unspecified.
- Found no loaded Zend OPcache in the installed PHP CLI-server runtime. The bundled official Windows php_opcache.dll exists. Updated the local artisan server child to load it when available, use 96MiB cache / 8MiB interned strings / 10,000 file cap, disable JIT and disk cache, and retain timestamp checks with one-second validation. Extension-unavailable platforms retain an explicit no-argument fallback. Upload settings remain intact. This caches source bytecode only, never private HTML, scan inputs/results or provider replies.
- Coalesced only identical currently active GET navigation requests, including locale headers in the key. Completed responses are cleared; POSTs and locale changes never reuse another request. Retained no-store, abort/stale-response handling and no POST replay. Temporarily pause decorative painting during transitions. Added numeric transient DOM request/header/body/commit timings, without URLs/input values, persistence, logging or external telemetry.
- Restarted only the verified owned artisan/web process to apply runtime arguments and retained the earlier ngrok callback/upload overrides; final parent web PID **26948**, worker **28104**, intentionally running as user services. Engine and scheduler retained; no .env/keys/TLS/OAuth-state changes, dependency installation or new service.

### Changed files

- `laravel/app/Console/Commands/ServeAmanLink.php`; new `laravel/tests/Feature/LocalRuntimePerformanceTest.php`.
- `laravel/resources/js/navigation.mjs`, `app.jsx`, `laravel/public/css/cyber.css`, `tests/frontend/navigation.test.mjs`; generated `public/build/amanlink.js` and manifest.
- `docs/PERFORMANCE_RECOVERY_DESIGN.md`, this log and local graph outputs. Actual public-page browser proof in excluded `output/react-ui/performance-navigation.jpg`. Previous completed login/tester work and unrelated existing edits were preserved.

### How to test / results

- Actual baseline local HTTP /up 2,910ms, /login 1,886ms, /directory 2,077ms; ngrok 2,069/2,102/2,364ms respectively. Final later local warm sequence (after its first 819ms request): **381 / 245 / 578ms**. Initial OPcache warm login was 361ms. Final HTTPS browser navigation: directory **2,501.1ms total** (headers 2,215.1ms, body 203.5ms), about-project **2,235.1ms total** (headers 2,030.6ms, body 142.3ms). Most of those samples' elapsed time preceded rendering. Complete sample sequences and limits are in the design note; no universal speedup percentage is asserted.
- Verified worker command actually loads the installed OPcache DLL, uses one-second source revalidation, and sampled **32.8MiB resident working set**, distinct from peak/total/shared cache and its 96MiB budget. No raw inputs, secrets, session cookies or OAuth state were printed/stored by measurements. HTTP probes used public routes and independent visitor sessions; browser accepted the ngrok website interstitial for the user's supplied site, without bypassing a browser TLS warning. No account creation, legal acceptance, external scan or sensitive-data inspection.
- From `laravel/`, process-local `VIEW_COMPILED_PATH=storage/framework/views/phpunit-interior`: `php vendor/phpunit/phpunit/phpunit --colors=never --no-progress --log-junit storage/framework/testing/performance-final.xml` — **334 tests / 5,775 assertions; 320 passed, 14 existing opt-in live-engine cases skipped**, no failures; 4m13.179s, 122MiB.
- Focused `php vendor/phpunit/phpunit/phpunit tests/Feature/LocalRuntimePerformanceTest.php tests/Feature/ProductPassTest.php --colors=never --no-progress` — **14 tests / 139 assertions passed**, 10.171s, 48MiB. `npm test` — **72/72 passed**, 3.290s, including in-flight-only deduplication, fresh GET after completion, no POST/locale reuse, separated timing, prior privacy/navigation/lifecycle/consent regressions. `npm run build` — **31 modules, 263.23kB / 80.81kB gzip**, 11.68s. Targeted diff checks passed. No engine implementation changed; Python unittest was not rerun.
- Refresh once with Ctrl+Shift+R to load the new bundle, then navigate normally. Compare /login, /directory and /about-the-project locally and via the current ngrok link. Re-run Lighthouse with the same audit settings in a clean profile/extension-free private window. Do not compare these browser timings to Lighthouse TBT or claim an unmeasured score. Inspect numeric data-navigation attributes if needed; no completed-page cache is retained. Closed the owned performance-preview tab after capture.

### Known limitations

- Remaining measured ngrok/browser waiting is around two seconds in these public-route samples. This includes server, tunnel/network and client conditions; it is not isolated proof that all delay is ngrok. Minute-long outliers were not reproduced after the changes, but every authenticated/tool route was not benchmarked. An exact slow route and fresh trace are needed if that symptom remains.
- No new Lighthouse score, TBT result, exhaustive long-task/extension attribution or cross-device guarantee. Heavy tool-specific decoder/library and unused-CSS audit findings are not declared solved. The user's warning about extensions is a reason for a controlled comparison, not an established diagnosis.
- Source edits can take up to one second to revalidate. OPCache is enabled through the supported artisan command, not every possible external PHP launcher; an unavailable installed extension does not silently claim acceleration. Static asset cache policy and private no-store semantics are unchanged.

- Follow-up runtime verification uses `LocalUploadReadiness.php` on direct loopback /up only: actual worker returned **enabled; used=29,276,664 bytes; free=71,380,552 bytes** (about 27.9MiB used), proving activation rather than inferring it from command arguments. The diagnostic header is excluded from forwarded/public requests by the same existing local-health guard, with focused tests. No script paths, credentials or inputs are exposed. Added that middleware to the changed-file list.

- Final local runtime/header regression command (same focused PHPUnit command above) passed **14 tests / 142 assertions**, 8.305s, 48MiB. The new header is absent on forwarded health requests. Graph refresh/query follows these final changes.

- Final authenticated-path safeguard: notification polling yields temporarily to a pending foreground GET navigation, retains actual data and resumes immediately at the original three-second cadence. Scan POSTs keep normal polling. Paths: `resources/js/notifications.jsx`, `notification-feed.mjs`, `app.jsx`, `tests/frontend/notification-feed.test.mjs`; new lifecycle regression verifies no competing request/data deletion and resumed cadence. This path has unit coverage, not an authenticated browser performance benchmark.

- Final notification-priority regression run: `npm test` — **73/73 passed**, 1.399s. The final build and graph refresh are recorded with the closing checks. The previous full PHP suite and final focused PHP/header checks remain applicable; no PHP changed for this last transport wiring.

- Closing build: **31 modules, 263.52kB / 80.89kB gzip**, 3.38s. Latest local `graphify update . --no-cluster`: **4,166 nodes / 8,390 edges**; source-path audit **0 prohibited paths**. Follow-up query targets opcodeArguments; notification priority and navigation sources are included in the refreshed graph. No remote/LLM indexing. Final incremental refresh includes this record.

## 2026-11-22 — Flask migration first slice

- The user directed replacement of the Laravel website with Flask. Queried the existing Graphify graph and read this work log. Laravel currently defines about 126 route statements and 93 view templates, so a full replacement requires staged parity work.
- Added `docs/FLASK_MIGRATION_DESIGN.md` before implementation. Added `flask_web/` with a bilingual RTL/LTR page, CSRF-protected language switch and local link scan through the existing FastAPI endpoint. External checks are always disabled in this slice. Missing engine credentials or failed engine calls return an explicit unavailable state. Scan input and responses are not persisted. Added environment-based setup instructions and pinned Flask dependency.
- Installed Flask 3.1.2 in the existing project virtual environment. `engine/venv/Scripts/python.exe -m unittest discover -s flask_web/tests -v`: 4 tests passed. Tests cover locale direction, CSRF, invalid input, missing secret and response projection. No PHP files or current launcher were changed.
- Remaining work: account and OAuth migration, SQLite models/migrations, consent and privacy workflows, all other scans, reporting, admin, complete bilingual UI, security parity, launcher switch, and broader integration/regression tests. Flask is not yet a drop-in replacement. No current Laravel/FastAPI full-suite result is claimed for this slice.
- Follow-up: exported the existing `studio` Arabic/English presentation copy as `flask_web/studio.*.json` and connected the compiled React home bundle and public CSS to Flask. React's JSON language mutation is handled with session CSRF. The local link form remains a Flask-rendered page. Unsupported React tool links show explicit unavailability. The launcher stays on Laravel because switching it now would remove functioning features. The focused unittest suite includes bundle serving and remains 4/4 green.
- User then authorized a stateless Flask scope without account/admin migration. Added generic Flask scan forms for message, file, QR, domain, email and breach endpoints. External lookups require an explicit checkbox where relevant; breach refuses requests without it. Link scanning remains on its dedicated route. Added `start-flask.ps1` for a separate local Flask preview at port 8081 without PHP. The original `start.ps1` still launches Laravel; public tunnel routing was not changed. Flask tests: `engine/venv/Scripts/python.exe -m unittest discover -s flask_web/tests -v` — 6/6 passed.
- Actual launcher probe in the sandbox did not establish live readiness: loopback probes were denied or timed out; an escalated probe timed out against Flask and found engine port 8000 refused. A direct Flask process did report binding port 8081, but a successful HTTP round trip was not observed. The direct test processes were stopped. An engine endpoint unittest run from the repository root first failed due an incorrect import working directory; a retry from `engine/` stalled on its first test and was interrupted. These are not passing integration results.
- Remaining: working local end-to-end launch, actual engine request checks, full scan/presentation parity, Universal Scan, privacy image, controlled lab and other permanent AmanLink X features, React pages beyond home, launcher/tunnel cutover, and broader regression tests. No full Flask replacement claim is supported yet.

### Continued Flask deployment work, same date

- Confirmed the loopback failure in the earlier sandbox run was environmental: the escalated `./start-flask.ps1` launched the FastAPI engine and Flask; local HTTP returned 200 for home, React asset and a synthetic link scan. Synthetic Universal text and controlled lab scans also passed through actual temporary Flask instances and the live engine. The lab response was confirmed to carry one actual evidence item and `origin=controlled_simulation`.
- Copied React source and static assets into `flask_web/`, added independent npm/Vite configuration, installed dependencies and rebuilt the 31-module React bundle successfully. Flask now serves its own assets, without reading Laravel files at runtime. Added stateless call assessment, image metadata inspection and clean PNG download, redirect observation with explicit inconclusive status, verified public directory snapshot, privacy/terms/about/learn pages, normal/expert result details and bilingual labels. Dropped family/account links from the new React context per the user's simplified scope. Domain and breach external lookups require a separate checked permission. The Universal Scan tool is labeled text-only until file auto-routing is migrated.
- Preserved the old launcher as `start-laravel.ps1`; `start.ps1` now runs `start-flask.ps1`, which starts FastAPI plus Waitress-hosted Flask on port 8080. Verified `./start.ps1` printed `Flask site: http://127.0.0.1:8080/`; local HTTP returned Web 200 / framework Flask / React asset 200 / link scan 200 and a separate Waitress Universal text scan returned 200. Started ngrok against port 8080. Its API reported `https://broadband-reappear-pout.ngrok-free.dev => http://localhost:8080`; an HTTPS probe beyond the visitor notice returned 200, `X-AmanLink-Web=Flask`, React asset marker, and Secure cookie. A synthetic local-only link scan through that HTTPS tunnel returned 200 with CSRF/session protection. The tunnel and Waitress/engine remain running as user services. A direct public visit may first show ngrok's normal visitor notice.
- Latest focused Python command: `engine/venv/Scripts/python.exe -m unittest discover -s flask_web/tests -v` — 14/14 passed. `npm run build` inside `flask_web` — 31 modules, 263.52 kB bundle, passed. Existing React frontend suite from `laravel/`: `npm test` — 73/73 passed. Actual controlled demo image inspection and in-memory clean PNG download via temporary Flask and FastAPI both returned 200. The older broad engine endpoint test run stalled and was interrupted; not a passing result.
- Remaining: file/image Universal Scan routing, fuller normal/expert reporting and provenance/availability presentation across every scanner, complete AmanLink X Local AI/Attack Prediction/Auto Protection/Self-Healing governance paths in the Flask web layer, possible directory refresh workflow, public browser qualification, and broad engine regression. The public link verifies the implemented Flask paths, not parity for every original Laravel route. No account, OAuth or admin migration is planned under the revised stateless scope, but permanent AmanLink X features remain in scope.

- Further same-day work: added Universal file routing through the actual `/extract/auto-probe` result and the matching QR/file scan, with explicit limited-coverage guidance. Actual local synthetic QR file through temporary Flask/FastAPI returned 200. Added verified public directory export (`flask_web/export_directory.py`), exporting only two `status=verified` entities and their verified domains from the legacy SQLite database; names, review timestamps, sources and domains only, no account/private tables. Added static privacy/terms/about/learn pages with FTC guidance source, call assessment, redirect inconclusive display, image inspection/clean PNG, and provider availability in technical results. Scoped React navigation to functioning stateless tools and removed the family link. Browser UI inspection showed the Arabic React home rendered and the scan form opened; this did not certify every tool's visual layout.
- Flask defaults to Waitress 3.0.2 on port 8080 through `start.ps1`; only owned prior Flask previews were stopped. `start-laravel.ps1` preserves the old launcher for rollback but is not invoked. Ngrok URL still forwards to port 8080; HTTPS GETs for home, auto, image, call, lab, directory and privacy returned 200 with Flask marker. HTTPS synthetic link POST with CSRF returned 200. The ngrok visitor notice appears for new visitors, separate from browser TLS warnings. A reviewed source link in the public directory is HTTPS-only.
- Final focused Flask unittest command now reports **16/16 passed**. `npm run build` from `flask_web` passed (31 modules; 263.52 kB bundle). Existing React tests in `laravel/`: **73/73 passed**. Escalated engine regression command from `engine/`: `./venv/Scripts/python.exe -m unittest tests.test_controlled_lab tests.test_image_privacy tests.test_universal_probe -v` — **31 tests, 30 passed, 1 opt-in OCR integration skipped**, 18.203s. The same engine command in the restricted sandbox stalled and was interrupted; the escalated run is the valid outcome. The initially attempted broad `test_scan_endpoints` run was interrupted and is not a passing result.
- Remaining limitations: Local AI has a real artifact in `engine/models/` but no active approved deployment in the SQLite registry; Flask therefore does not claim an active supplemental model. Self-Healing approval/rollback and other permanent AmanLink X web governance still need implementation under the account-free scope. The directory snapshot requires manual refresh if verified source records change. Universal mixed input review/override and comprehensive normal/expert reports are incomplete. This remains a functioning Flask site with a public link, not a parity claim for all former Laravel features.
- The default launcher now also discovers or starts ngrok when installed and prints the HTTPS link. A subsequent real `./start.ps1` run reported both `http://127.0.0.1:8080/` and the existing HTTPS ngrok URL. Browser UI inspection confirmed React rendered in Arabic and navigation opened the Flask link form. Updated the copied React privacy text to match the stateless site and mapped engine 413/422 to bilingual invalid-input states. Flask tests are now **16/16 passed**. The running Waitress process must be refreshed to load these last source/copy edits; the final refresh and checks are still pending in this entry.
- The Waitress process was refreshed and a final public HTTPS smoke check returned home 200 / Flask, Universal file form 200, and synthetic local-only link scan 200. `compileall` and focused Flask unittest passed, 16/16. The public home response contains JSON-escaped React copy, so a raw HTML substring check cannot verify the new privacy sentence; the browser receives the updated dictionary from the server.
- Resource audit found `RequestSecurity.HEAVY_UPLOAD_PATHS` already acquires the named cross-process `MachineGate` before parsing large uploads. An attempted second gate inside handlers caused three 503 regressions; those duplicate acquisitions were removed. Added a focused test that verifies the existing admission gate returns explicit 503 unavailable when busy. Escalated affected engine suites now pass **32 tests, 31 passed, 1 opt-in OCR integration skipped**, 17.408s. No duplicate gate remains in the engine endpoints.
- The Waitress launcher now explicitly sets 4 threads, a 16-connection limit, 120-second channel timeout and 101 MiB maximum request body. Actual sampled listener working sets were 19.8 MiB (Waitress) and 17.8 MiB (FastAPI), with private bytes 43.2 and 70.3 MiB respectively; these are one snapshot, not peaks or total platform memory. Peak concurrent upload usage still needs measurement. The changed Waitress options require one more owned-process restart and final readiness probe.
- Final owned Waitress restart applied those limits; process command inspection confirmed threads=4, connection-limit=16 and max-request-body-size=105906176. The public HTTPS `/tools/auto-file` returned 200 with the Flask marker after restart; `start.ps1` again printed the same local and public links. Remaining full-parity and governance limitations above still apply.
- Controlled lab result presentation now shows observed blocked-action count, whether ephemeral identity was exercised, explicit isolated-browser unavailability, and bilingual hypothetical next steps from actual engine response fields. No action is claimed blocked when the engine reports zero. Flask focused tests now pass **17/17**; a real public HTTPS controlled `cross_origin` fixture returned 200 with the controlled-simulation and hypothetical labels after a verified owned Waitress restart. The site and public link remain running.

### Architecture handoff before model switch

- User scoped this turn to architecture and an economical handoff. Added `docs/FLASK_ARCHITECTURE_HANDOFF.md` with runtime ownership, verified navigation defects, implementation order and release checks. Added the navigation correction note to `docs/FLASK_MIGRATION_DESIGN.md`.
- Queried the existing local graph and cross-checked Flask routes and React source. No application code or running services were changed. Runtime suites were not rerun for this documentation-only turn. The Tools catalog, shared page/form contract and per-tool audit remain implementation work.

### Flask Tools catalog and navigation repair

- Added `GET /tools` with the React search/filter catalog and a server-rendered list. Fixed home CTAs, removed the catalog's account assumption, and kept same-origin links relative. Updated the standalone Jinja pages with shared navigation and a language switch that returns to the current tool. React handles home/catalog transitions while tool forms use native requests, including the image scrub download button. Tool results and errors link back to the active tool. An engine response explicitly lacking a verdict now says so, and known incomplete checks have their own notice.
- Changed `flask_web/__init__.py`, `frontend/{app.jsx,screens.jsx,locale.mjs}`, the React bundle, `templates/` and `tests/test_app.py`. Ran `engine/venv/Scripts/python.exe -m unittest discover -s flask_web/tests -q` (**19 passed**) and `npm run build` in `flask_web` (**31 modules**). No engine code changed in this pass.
- Restarted the verified Waitress listener via `./start.ps1`. Browser confirmed home → Tools → search → Image privacy and language change on the same tool. Public HTTPS verified 19 GET pages as Flask, a local-only sample link scan, and a PNG attachment from the controlled image fixture. Loopback submissions for message, file, QR, email, Universal text/file, call, controlled lab and unconsented redirect observation returned 200. Domain and breach returned 422 without permission as expected. Auto-review rejected sending the fixture batch, including the email fixture, through the public tunnel. The batch ran over loopback instead.
- Remaining scope includes provider results with consent, Universal mixed-input review, and the permanent model governance work tracked in `docs/FLASK_ARCHITECTURE_HANDOFF.md`. Browser verification covered the catalog flow and language, while downloads and remaining forms were exercised via HTTP.

### Restore the pre-migration Studio identity on Flask

- User clarified that Flask stays and the last design before migration is the visual reference. Reused the Studio React header, footer, fonts, colors, background and result styling through one Flask layout. Replaced plain tool forms with Studio forms, including the two-column message workspace. Restored eight footer links with content appropriate to the account-free app and redirects for public URLs including `/message`, `/scan/file`, `/privacy/image`, and `/lab/defense`. Old Laravel source remains as the migration reference and does not run with Flask.
- Message editing now accepts pasted text, source selection and a screenshot. The browser sends the screenshot to a CSRF-protected Flask endpoint and the local FastAPI extractor, then shows editable text for review. The response projects only text and does not restore screenshot QR comparison. Native submissions preserve upload/download behavior. React handles same-origin GET navigation through the shared shell.
- Changes: `flask_web/__init__.py`, `templates/`, `frontend/app.jsx`, `frontend/message-editor.mjs`, `static/css/flask-studio.css`, built bundle, `tests/test_app.py` and `start-flask.ps1`. `engine/venv/Scripts/python.exe -m unittest discover -s flask_web/tests -q`: 21 passed. `npm run build` in `flask_web`: 32 modules, 264.70 kB (81.31 kB gzip). Engine code unchanged.
- Browser verified the restored Arabic message workspace, editable message → real local scan → result with Studio footer → privacy page. Actual loopback screenshot POST with a repository fixture returned 200 and 66 editable characters. One warm HTTP sample returned 6–8 ms for home, catalog, message and link form; this measures local HTTP only.
- Initial repeated HTTPS checks timed out. Waitress reported hitting its 16-connection limit. Revised the finite limit to 32, idle cleanup interval to 10 seconds and channel timeout to 60 seconds, keeping four worker threads and the body cap. Restarted the verified Waitress listener with `./start.ps1`. Final public GETs for message, catalog, link scan, image privacy, FAQ, about and contact returned 200 with Flask and the footer. No load-test capacity claim.
- Remaining: the account-free site still lacks some detailed behaviors of the prior application, including screenshot QR comparison, Universal mixed-input review, full advanced result presentation and model governance. Archived Laravel files were not deleted during this restoration.

### Restore public reading pages, directory cards and QR design

- Compared the last Blade layouts for legal/public pages, the official directory and QR with their Flask counterparts. Ported the original indexed reading layout to all eight footer pages and restored bilingual sections. Reused applicable copy from the original locale files and rewrote sections for the current account-free behavior. The contact page has guidance and related routes. There is no configured project contact channel or functioning contact-ticket inbox in Flask.
- Rebuilt the directory with the original search, type filter, Arabic names, cards, reviewed contacts and expandable sources. Re-exported only verified records with reviewer and timestamp from read-only SQLite. The current snapshot contains two reviewed Jordanian organizations, two domains, one phone record and two reporting channels. A manual refresh is needed when reviewed data changes.
- Reused the original QR two-column layout, styled drop zone and local jsQR with its license. QR assets load on the QR page. Camera starts on explicit choice, reveals a redacted text preview, stops after decoding and sends the payload only on a separate submit to the existing local engine. No URL is opened by the QR tool. The original picker styling is also shared by files, email, images and message screenshots.
- Changed `flask_web/public_pages.py`, `data/`, `export_directory.py`, `__init__.py`, public and QR templates, QR browser scripts and tests. `engine/venv/Scripts/python.exe -m unittest discover -s flask_web/tests -q` reported 23 passes. `node --test flask_web/tests/qr-camera.test.mjs` passed a simulated decoder/camera check, and `node --check` passed for both QR scripts. No engine code or React bundle source changed in this pass.
- Restarted the verified Flask process via `./start.ps1`. Browser inspection confirmed the Arabic FAQ section index, original directory cards and QR upload/camera layout. All eight HTTPS footer pages returned 200 with the legal layout and section content. The real synthetic QR upload and decoded-payload POST returned 200 over localhost. Physical camera permission and hardware were not tested.

### Backend readiness, metadata regression, tool review and Google sign-in

- A user reproduced a 500 in image privacy. Reproduced it over loopback and traced it to the live Waitress process running old Python code while its new Jinja result template required `tool_details`. After verified Flask reload, the actual demo image produced a metadata report and downloadable PNG, both 200. The report shows grouped, localized metadata and the image is not retained. The new inspection view is covered through Flask's HTTP test client as well.
- Fixed the home CTA to target `/tools` and checked the real browser click. Restored the original six bilingual awareness questions and per-session progress. Fixed the redirect adapter to accept the engine's `complete` response and display observed hops without query strings. Restored the registration report cards and added targeted inputs and disclosure text.
- User explicitly selected Google sign-in. Implemented optional OpenID Connect with state, PKCE, nonce and Google's ID token verifier. It keeps only a temporary sign-in marker and does not collect Google email or persist tokens. Imported the existing three Google settings without printing them to a Windows-user-encrypted file under `.run`; no .env values changed. Reloaded the owned ngrok process with request inspection disabled and verified that state. Public OAuth start returned 303 to Google with the configured callback and invalid state returned 400. Full sign-in with a real account requires the user to authenticate.
- Changed `flask_web/__init__.py`, `google_login.py`, `public_pages.py`, data, templates, React home/header and bundle, Flask tests, `start-flask.ps1` and `import-flask-google.ps1`. `engine/venv/Scripts/python.exe -m unittest discover -s flask_web/tests -q` passed 27 tests. React build passed with 32 modules. No scanner implementation changed. Public awareness submission and local-only scan returned 200 and FastAPI health returned 200. No additional provider lookups were run without specific permission. Existing Flask backend and tunnel were left running.

### Scanner reliability and coverage audit

- User reported broad failures and inaccurate scans without a specific failing input. Local Flask, FastAPI and the HTTPS tunnel returned HTTP 200 during diagnosis. The public browser opened the link form and produced a real result. This did not reproduce the user's complete outage.
- Found two migration gaps: the Flask bridge omitted reviewed official entity references, and the direct link form prevented reputation permission and rejected bare addresses. Now the bridge sends a bounded copy of the reviewed snapshot; the direct link form accepts bare domains and offers separate explicit permission for Google Safe Browsing and VirusTotal. The result shows engine summaries and actual coverage, including skipped, pending and unavailable providers. File hash, message and email DNS consent text names what will be sent. The QR scanner now distinguishes completed provider results from pending or unavailable results for each code. No thresholds or model activation changed.
- A controlled Lab request returned 503 during a live audit, then the direct engine check and repeated full local audit succeeded. No cause was established for that occurrence. Flask now displays known engine resource refusals in Arabic and English without fabricating a verdict. Added an encrypted Windows-user session key so future Flask restarts do not invalidate existing forms. Verified by starting a form session before a reload and successfully scanning with the same token afterward. Added retirement for the legacy offline shell worker on the reused origin. This is a precaution for stale clients, not a confirmed cause of the user's report.
- Tests: `engine/venv/Scripts/python.exe -m unittest discover -s flask_web/tests -q` passed **32 tests**. From `engine/`, with `PYTHONPATH` set to its `tests` directory, `./venv/Scripts/python.exe -m unittest tests.test_qr_hardening tests.test_weighted_links tests.test_message_analyzer tests.test_file_inspection tests.test_email_scanner tests.test_url_reputation -q` passed **75 tests**. The initial invocation lacked that fixture import path. `engine/venv/Scripts/python.exe flask_web/tests/live_scan_smoke.py -v` passed its 3 suites on repeat, covering actual link, message, QR, file, email, image, Universal text/file, lab and call results plus the expected redirect/domain/breach no-consent states. Public bare-domain scan returned 200 and displayed providers as not requested. Both services and the tunnel remained running.
- Changed `flask_web/engine_reference.py`, `__init__.py`, result and tool templates, legacy shell retirement scripts, Flask tests and live smoke script, `engine/core/qr_scanner.py`, `engine/tests/test_qr_hardening.py`, `start-flask.ps1`, and migration notes. Tests demonstrate coverage and integration for known synthetic cases. They do not establish overall accuracy on real traffic. External providers were not contacted during the audit.

### Public tools and authenticated Flask pages — 2026-11-23

- Removed public domain registration, breach, call evaluation and Defense Lab routes and presentation. The engine implementations and old Laravel source remain available as development references. The awareness page now contains three reviewed video links and no practice submission. The trusted directory is a highlighted sticky header link. The homepage and dedicated Comprehensive Scan form both send one text or file input to the same local type-aware route. The file tool remains separate.
- Restored the Google-backed profile, settings, saved history filters/details/export/deletion, and an admin interface with local statistics, account suspension, encrypted provider configuration, public content and trusted directory editing, and an administration event trail. Admin access requires the configured moderator email verified by Google; sensitive mutations require recent authentication. Scans run for guests. Only explicitly saved, allowlisted metadata is written to `.run/flask.sqlite`. Provider permissions remain per check. No environment file was modified.
- Files include `flask_web/{__init__,google_login,account_routes,account_store,engine_reference,awareness,public_pages}.py`, the Studio templates, bilingual data, React source and bundle, `flask_web/tests/`, and `docs/FLASK_SITE_RESTORATION.md`. A bundle rebuild briefly exposed a missing file crash; Flask now renders the server fallback during that interval. The `/about-the-project` legacy route was fixed and added to the running-site audit.
- Verified `engine/venv/Scripts/python.exe -m unittest discover -s flask_web/tests -q` (31 passed), `npm run build` (32 modules, 81.72 kB gzip), `node --test tests/qr-camera.test.mjs` (one passed), and `engine/venv/Scripts/python.exe flask_web/tests/live_scan_smoke.py -v` (four passed, including 21 public pages, guest/private access and actual loopback scans). From `engine/` with `PYTHONPATH` set to `tests`, `./venv/Scripts/python.exe -m unittest tests.test_qr_hardening tests.test_weighted_links tests.test_message_analyzer tests.test_file_inspection tests.test_email_scanner tests.test_url_reputation -q` passed all 75 tests outside the default socket sandbox after the sandboxed run stalled. Public browser verification covered the Arabic home submitting a real `example.org` scan, pinned directory, awareness and the English LTR switch. The active service was restarted using `start.ps1`. The configured legacy administrator email was present; no actual Google account was used for the sign-in callback test. External scan providers were not contacted.
- `graphify update . --no-cluster` updated 4,528 nodes and 9,159 edges. The follow-up query found `AccountStore`, `scan_receipt`, `history_record` and the admin entry points; the graph contained no `.run`, database, environment, storage, log or dependency paths in the path audit.
- Scope limits: comprehensive scanning accepts one input per request; advanced mixed-input review is not ported. Existing Laravel history, legal/support inbox, community moderation, family sharing, evaluation and model-governance administration were not migrated. The admin's base account, service and publication controls are implemented separately in Flask. Historical migration and operational tests for those legacy workflows remain outstanding.

### All-in-One Target Analyzer — 2026-11-23

- Added a bilingual Flask tool at `/tools/target` and a shared FastAPI analysis endpoint at `/scan/target`. The tool is discoverable from the homepage, Tools and the existing link scan. A single URL/domain/IPv4/IPv6 input is validated and classified locally. JSON and HTML use the same report, with distinct URL, redirect/TLS, domain, and IP data. URL structure includes query field counts and neutral pattern notes without returning query values. Literal IP scope is an observation and does not receive a URL safety verdict.
- Separate opt-ins control DNS/registration, HTTP observation and reputation. Bounded concurrent modules reuse pinned public HTTP transport, authority RDAP/WHOIS and the verified TLS redirect worker. The extended worker follows ordinary HTTP redirects and unambiguous Refresh/meta refresh directives without running code; it returns status, selected headers and certificate details, with URL queries omitted. The default legacy redirect mode still reads no response body. Passive VirusTotal records supply domain and IP vendor counts and reported country/ASN/network owner; public IPs derived from A/AAAA are capped at four. PTR, DNS, registration and provider failures do not prevent the other checks. No port/service probes, precise geolocation, aggregate abuse score, or private destination connection was added.
- Files: `engine/core/{target_analyzer,redirect_analysis,redirect_worker,registration_lookup,request_security}.py`, `engine/external/target_reputation.py`, `engine/main.py`, `flask_web/{__init__,target_copy}.py`, `templates/{target,index}.html`, Studio locale data and CSS, target tests and `docs/TARGET_ANALYZER_DESIGN.md`. No input caching, history storage or new credential settings were added.
- Flask unit command `engine/venv/Scripts/python.exe -m unittest discover -s flask_web/tests -q` passed 35 tests. From `engine/` with `PYTHONPATH` set to its `tests` directory, `./venv/Scripts/python.exe -m unittest tests.test_target_analyzer tests.test_redirect_analysis tests.test_domain_scanner tests.test_weighted_links tests.test_url_reputation -q` ran 54 tests (53 passed; one live RDAP test skipped because provider consent was not granted). Redirect, DNS, registration and provider edge behavior used controlled fixtures. No real third-party checks were requested for this verification.
- Reloaded the owned Flask and engine listeners through `start.ps1`. `engine/venv/Scripts/python.exe flask_web/tests/live_scan_smoke.py -v` passed all five live tests, including real JSON reports for all four target types with network lookups unchecked. The public browser rendered an Arabic guest IPv6 report. `graphify update . --no-cluster` refreshed 4,592 nodes and 9,363 edges; the follow-up query found `parse_target`, `analyze_target`, `target_endpoint`, and `inspect_ip`.

### Unified Link Scan entry point — 2026-11-23

- The public website now has one link analysis card, **Link Scan / فحص الروابط**, at `/scan/link`. That page uses the target analyzer for URLs, domains and IPv4/IPv6, in HTML and JSON. Removed the old link form and standalone redirect tool. Its optional HTTP observation remains part of Link Scan. `/tools/target` and `/tools/link` GETs lead to the unified page. The previous analyzer's POST remains an alias. Older link form fields can still submit local scans; their URL-only permission is not reused for broader domain/IP disclosure.
- Existing signed-in users can still explicitly save link metadata, and legacy redirect history records still render with a link to the merged tool. The homepage Comprehensive Scan still accepts text and files. Changed `flask_web/__init__.py`, `target_copy.py`, Studio locale data, target/result/tool/profile/admin templates, target and site test suites, and `docs/TARGET_ANALYZER_DESIGN.md`. No engine code or React bundle code changed.
- `engine/venv/Scripts/python.exe -m unittest discover -s flask_web/tests -q` passed all 37 tests. Coverage includes a single catalog entry, retired redirect GET/POST returning 404, legacy analyzer GET/POST compatibility, opt-in preservation, and retained history. No external providers were contacted.
- Reloaded the project's Flask listener through `start.ps1`. `engine/venv/Scripts/python.exe flask_web/tests/live_scan_smoke.py -v` passed all five live checks, including the merged tool with all four target input types. `graphify update . --no-cluster` rebuilt 4,593 nodes and 9,377 edges; the follow-up query found the merged route and alias.

### Link Scan results based on the supplied reference — 2026-11-23

- Replaced the post-scan layout with the reference's dark verdict card, ordered route and IP panel, coverage cards, evidence and collapsible details. The bilingual form remains on the GET page. The route shows the normalized input separately from observed hops and marks a final destination only after a completed trace. Country codes and flags are attributed to a provider and appear beside a hop only when connected IP and provider IP are identical. DNS answers are labeled as resolution results.
- The engine exposes the pinned connected address that produced each HTTP response and validated completed VirusTotal vendor counts. The headline and saved metadata use the same assessment. Only completed warnings about the submitted URL affect URL reputation in the headline; a verified TLS error is a caution. Pending lookups and related domain/IP vendor data do not supply a safety verdict. Ratios count observed flagged reports divided by the four validated categories, excluding timeouts; no default denominator or country is synthesized. No additional network calls, thresholds or detection accuracy claim were introduced.
- Changed `engine/core/{target_analyzer,redirect_analysis}.py`, `engine/external/url_reputation.py`, `flask_web/{__init__,target_report,target_copy}.py`, `templates/{target,target_result,target_details}.html`, `static/css/flask-studio.css`, the linked tests and `docs/TARGET_ANALYZER_DESIGN.md`. Flask `engine/venv/Scripts/python.exe -m unittest discover -s flask_web/tests -q` passed 39 tests. From `engine/` with `PYTHONPATH` pointing to its tests, `./venv/Scripts/python.exe -m unittest tests.test_target_analyzer tests.test_redirect_analysis tests.test_url_reputation tests.test_weighted_links tests.test_qr_hardening -q` passed 54 tests. Positive and pending provider scenarios used synthetic fixtures; the tests do not measure general phishing detection accuracy.
- Reloaded both services through `start.ps1`. `engine/venv/Scripts/python.exe flask_web/tests/live_scan_smoke.py -v` passed five live checks. Inspected the public Arabic report for `https://example.org` in the browser, confirmed the RTL layout and expandable details, and confirmed that four unchecked external checks render without invented vendor counts. `graphify update . --no-cluster` refreshed 4,605 nodes and 9,408 edges; the follow-up query found `finish_target` in the analysis flow.

### Shared results for the other scanners — 2026-11-23

- Reused the Link Scan verdict card, shield, coverage card style and evidence view for file, message, email, QR and image results. Comprehensive Scan uses the report for the returned scan type, including QR detected in an uploaded file. Results with caution or potential threat place evidence before observed properties. Other reports lead with the observed properties. Reports show provider states and valid vendor counts only where applicable. Image metadata uses a neutral observation card, actual metadata groups and a clear scope note. Its cleaned PNG download still works.
- Changed `flask_web/{__init__,scan_report}.py`, `templates/{index,image_result,report_components,scan_result,target_result}.html`, `static/css/flask-studio.css`, Flask tests and `docs/SCAN_REPORT_LAYOUT.md`. The shared projection does not render raw message text, uploaded email headers, Wi-Fi credentials or complete message links. Existing engine verdicts and exposure requirements are unchanged. Empty or unavailable data do not become invented evidence.
- `engine/venv/Scripts/python.exe -m unittest discover -s flask_web/tests -q`: 44 passed, including per-type order, real-count formatting, mail trust boundaries, non-URL QR and image observation fixtures. `engine/venv/Scripts/python.exe flask_web/tests/live_scan_smoke.py -v`: all five passed after reloading Flask through `start.ps1`. The live smoke exercised links, messages, file properties, QR, Comprehensive Scan routing, email, image and the downloaded PNG. Public browser verification with a synthetic message showed an Arabic RTL result with evidence first, message analysis second and provider coverage third. No real external providers were contacted, and engine code was untouched.
- `graphify update . --no-cluster` refreshed 4,627 nodes and 9,469 edges. The verification query found `build_scan_report`, `report_sections` and `report_checks`.

### GitHub publication of the Flask version — 2026-11-23

- Prepared the Flask/React source and built assets, PowerShell startup and Google settings helper, shared FastAPI runtime dependencies, focused regression tests, synthetic fixtures, and Flask documentation for publication on `origin/fix/full-product-pass`. Added a fresh-install guide and a link to it from the project README. Prior Laravel working changes, private settings, databases, logs, caches, dependency trees, and unrelated generated artifacts remain outside this release.
- Verified a clean export of the staged Git tree with no private configuration. `python -m unittest discover -s flask_web/tests -q` passed 44 tests. From `engine/`, `python -m unittest tests.test_target_analyzer tests.test_redirect_analysis tests.test_url_reputation tests.test_qr_hardening tests.test_image_privacy tests.test_controlled_lab tests.test_resource_limits tests.test_link_scanner -q` passed 88 tests. `node --test flask_web/tests/qr-camera.test.mjs` passed. Both servers started together on isolated loopback ports, served the compiled React asset, and passed all five tests in `flask_web/tests/live_scan_smoke.py` with synthetic inputs. Google sign-in and live external providers require private settings and were not exercised against production accounts.
- Refreshed the local code graph with `graphify update . --no-cluster` (4,628 nodes and 9,475 edges). The verification query found the Flask report builder, React app entry point, launcher, and target analyzer.
