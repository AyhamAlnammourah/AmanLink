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
