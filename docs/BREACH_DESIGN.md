# HIBP breach and password exposure checks / فحص التسريبات

Verified official documentation on 2026-11-12 before implementation:
https://haveibeenpwned.com/API/v3 (account search, response codes, rate limits,
Pwned Passwords, CORS and attribution sections).

Direct account search uses the URL-encoded complete email, a subscription
hibp-api-key and an identifying user-agent. Explicit consent is required both
in the reusable core and in the web flow. Request truncateResponse=false for
breach names, dates and data classes. HTTP 404 is not_found; 429 is inconclusive
with Retry-After; 401/403, 5xx, timeouts and malformed responses are inconclusive,
never a clean result. Missing credentials do not cause a request. HTTPS and TLS
verification remain enabled; redirects are not followed to prevent key leakage.
Use five-second per-operation timeouts and bounded response reads. No automatic
retries or persistent caching. Observe a bounded process-local, credential-scoped
Retry-After cooldown that retains no email or lookup results.

Official docs now additionally describe a separate six-character email hash
range endpoint on eligible plans; it is not the five-character password API.
This implementation deliberately uses direct consented account lookup, not that
optional subscription-specific endpoint. Never claim an email lookup is protected
by the password range protocol. HIBP data requires visible linked attribution.
Sensitive, retired, opted-out and unknown breaches may be absent; no match is
not proof of safety. A listing is not proof of current account compromise.
Spam-list/unverified flags are retained for context without inventing findings.

Persist only a nullable breach count in history/cases, in addition to existing
scan type, verdict and timestamp metadata. Use generic summaries, never email,
breach names, dates, data classes, raw responses, provider descriptions or evidence
in persistent summaries/captures/logs/caches. Scrub even still-valid old signed
captures before new storage. Invalid form inputs must not flash the email into
session storage. Results use no-store; service worker must not cache them.
Existing stored records are not deleted or rewritten by this change.

Optional password exposure is an independent browser-only check, with explicit
consent and no raw-password endpoint. Require secure context and Web Crypto;
otherwise disable the control with a clear inconclusive message. SHA-1 is used
only as HIBP's lookup protocol, not password storage. Hash UTF-8 without trimming;
send only the first five uppercase hex characters directly to Pwned Passwords
on explicit submission, never keystrokes. Add-Padding:true, omit credentials and
referrer, no-store, HTTPS only, refuse redirects, five-second timeout. Compare the
35-character suffix locally; ignore zero-count padding; malformed/empty/error
responses are inconclusive (a password-range 404 is never not_found). Never send
the full hash/suffix/password to Laravel or engine, and never store them. Clear
the input; JavaScript cannot guarantee zeroization of immutable strings or OS/
browser memory. No persistence even of password exposure results. Prefix/IP
disclosure and compromised browsers/extensions remain limits. Do not type an
active password into any other control; this control operates only with local
browser hashing available.

الفحص قائم على بيانات HIBP وليس مصنّفًا مدرّبًا. عدم وجود نتيجة لا يضمن
الأمان. يُرسل البريد كاملًا فقط بموافقة صريحة، وتُجزّأ كلمة المرور داخل
المتصفح دون إرسالها أو إرسال تجزئتها الكاملة إلى التطبيق أو إلى HIBP.

Tests use explicitly synthetic HTTP responses only, without real emails, keys,
passwords or paid requests. PHPUnit verifies consent, bilingual rendering and
count-only persistence; Python unittest verifies provider status and schema;
Node tests exercise browser hashing and mocked HTTP without a DOM or network.

## Testing and validation / الاختبارات والتحقق

From `engine/`:

```powershell
.\venv\Scripts\python.exe -B -m unittest discover -s tests -p test_hibp.py -v
.\venv\Scripts\python.exe -B -m unittest discover -s tests
```

From `laravel/`:

```powershell
php vendor/bin/phpunit --filter BreachPrivacyTest
php vendor/bin/phpunit --exclude-group live-engine
node --test tests/browser/password-exposure.test.mjs
```

2026-11-12 results: nine mocked HIBP Python tests passed; full Python suite ran
105 tests, OK with one unrelated opt-in RDAP live check skipped. Five new PHPUnit
tests passed; full non-live Laravel suite passed with 83 tests / 658 assertions.
Six Node tests passed, including exact prefix-only requests, UTF-8/whitespace,
padding, no-consent/no-crypto, HTTP errors and timeout behavior. No real email,
paid account request or live password request was used during validation.

Manual browser review (not run automatically): sign in and visit `/scan/breach`.
Without consent, verify the account check is inconclusive. With an active API
subscription configured through the existing administrator provider controls,
explicitly consent to a lookup of an address you are authorized to check. Check
attribution, returned dates/classes, 404 vs 429, and count-only history/cases.
For the separate password check, use only a synthetic unused test string and
inspect Network: one direct GET to api.pwnedpasswords.com/range/{5 hex characters},
Add-Padding:true, no application POST or full hash/password. Nothing is requested
while typing; the input clears on submission. Verify Arabic RTL and that insecure
contexts or missing Web Crypto keep the input disabled. Serve .mjs with JavaScript
MIME type. No JS dependency or build is required; existing public-shell caching
does not cache this module, authenticated HTML or scan POSTs.

Known limits: no live subscription/key was validated, no browser visual review
or optional full local-service integration suite was run, and process-local rate
cooldowns are not shared between workers. HIBP may exclude records; no result is
a guarantee of safety or current compromise. Browser-local hashing protects the
outbound payload, not a compromised browser/device. No changes were made to
environment files, credentials, migrations or existing user records.

## Changed files / الملفات المعدّلة

- `engine/core/breach_scanner.py`, `engine/external/hibp.py`, `engine/external/apis.py`,
  `engine/main.py`, `engine/tests/test_hibp.py`
- `laravel/app/Services/BreachPrivacy.php`, `laravel/app/Services/CaseReports.php`
- `laravel/app/Http/Controllers/ScanController.php`, `laravel/app/Http/Controllers/CaseController.php`
- `laravel/bootstrap/app.php`
- `laravel/resources/views/scan/breach.blade.php`, `laravel/resources/views/scan/result.blade.php`
- `laravel/resources/views/components/breach-analysis.blade.php`,
  `laravel/resources/views/components/hibp-attribution.blade.php`,
  `laravel/resources/views/components/save-case.blade.php`
- `laravel/resources/views/profile/scan.blade.php`, `laravel/resources/views/cases/show.blade.php`
- `laravel/lang/en/breach.php`, `laravel/lang/ar/breach.php`
- `laravel/public/js/password-exposure.mjs`, `laravel/tests/browser/password-exposure.test.mjs`,
  `laravel/tests/Feature/BreachPrivacyTest.php`, `README.md`, `docs/BREACH_DESIGN.md`
