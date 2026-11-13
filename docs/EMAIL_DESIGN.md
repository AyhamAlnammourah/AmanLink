# Email analysis / تحليل البريد

Research basis: RFC 8601 Authentication-Results, RFC 7489 identifier alignment,
RFC 5322 message syntax, and dnspython Resolver timeout/lifetime documentation.

- https://www.rfc-editor.org/rfc/rfc8601.html
- https://www.rfc-editor.org/rfc/rfc7489.html
- https://www.rfc-editor.org/rfc/rfc5322.html
- https://dnspython.readthedocs.io/en/stable/resolver-class.html

Parse bytes with Python email.policy.default, retaining repeated header order.
Uploaded Authentication-Results and Received headers are untrusted assertions:
there is no configured receiving-server trust boundary. Never label them as
independently authenticated. Compute strict and relaxed alignment from reported
SPF smtp.mailfrom / smtp.helo (only a null reverse path) and DKIM header.d values,
separately within each Authentication-Results header. Never combine different
authserv-id assertions into a pass. DKIM-Signature presence is not verification.
No sending IP SPF evaluation or cryptographic DKIM verification is performed.

DNS is off by default. Explicit dns_consent authorizes only TXT lookups for the
From domain's SPF and DMARC records, including organizational-domain DMARC
fallback. Use five-second timeout/lifetime per query, search=False; distinguish
absent, invalid and unavailable. Current DNS policy cannot establish past delivery
authentication. Policy records do not validate a message. Show both alignment
modes and state when relaxed defaults, rather than a retrieved policy, are used.

Display-name spoofing checks embedded mailbox/domain discrepancies, not vague
brand substring guesses. A Reply-To mismatch can be legitimate. These findings
are rule-based guidance; no identity or safety guarantee is made.

This is a conservative subset parser for SPF/DKIM/DMARC results, quoted property
values and nested comments, not a general RFC 8601 implementation for arbitrary
authentication methods. Ambiguous duplicate SPF/DMARC methods, malformed syntax
and unknown result tokens are inconclusive. Both alignment modes are computed
from uploaded assertions, not independently authenticated identifiers. A current
DNS policy selection does not rewrite a historical receiving-server result.

Extract at most five unique HTTP(S) targets from inline text and HTML links
(not attachments). Reuse the local link scanner without external provider calls
or visits. Links/headers/addresses are request-only and escaped in expert view;
normal mode shows a one-sentence verdict. Neither mode verifies attachments.

Persist only counts and availability/verdict metadata. Remove address/header
fields from email history and private-case captures; no raw email or subject,
Message-ID, Received chain or extracted URLs in persistent storage. Responses
are no-store. Framework-managed temporary upload buffers exist only for the
request and must be closed/deleted; no application copy is created. Synthetic
.eml fixtures contain reserved example domains and no real correspondence.

حدود الفحص: الترويسات المرفوعة قابلة للتزوير، ولا نتحقق تشفيريًا من DKIM
ولا نعيد تنفيذ SPF. استعلام DNS اختياري ولا يثبت صحة البريد، ولا تُحفظ
الترويسات أو العناوين أو الروابط في السجل أو تقارير الحالات.

## How to test / الاختبار

From `engine/`:

```powershell
.\venv\Scripts\python.exe -B -m unittest discover -s tests -p test_email_scanner.py -v
.\venv\Scripts\python.exe -B -m unittest discover -s tests
```

From `laravel/`:

```powershell
php vendor/bin/phpunit --filter EmailAnalysisTest
php vendor/bin/phpunit --exclude-group live-engine
```

Fixtures `email_pass.eml`, `email_fail.eml`, and `email_spoofed.eml` are explicitly
synthetic correspondence using reserved domains. The pass fixture establishes a
reported aligned pass, not independent authentication. Expected risk values are
respectively no_warning, use_caution and potential_threat. Unit tests cover
strict/relaxed alignment, SPF-only mismatch, DKIM-only pass, null reverse path,
ambiguous syntax, duplicate headers/methods, missing data, DNS presence/absence/
outages and policies, five-link limits, attachment exclusion, bilingual evidence,
HTML escaping, explicit consent, no-store responses and metadata-only history/cases.

Manual UI: sign in, open `/scan/email`, upload each fixture, leave DNS unchecked,
and expand Expert mode. Repeat with explicit DNS consent. Confirm the normal
summary remains one sentence and expert data is not a claim of trusted receipt.
Private cases and history intentionally cannot replay headers or extracted links.

The existing service worker caches only public shell assets and excludes POST
responses and authenticated result HTML. No asset build or cache-version change
is required for these server-rendered templates. Request responses also use
Cache-Control: no-store. No email data is written to application cache or logs.

Live DNS smoke check on 2026-11-12 queried only example.com (no email submitted):
SPF present, DMARC present, p=reject, aspf=s, adkim=s. This observation is time-bound,
is not a fixture verdict, and is never used as a production fallback.

## Completion record / سجل التنفيذ

2026-11-12: 17 email-specific Python tests passed; full Python suite ran 96 tests,
OK with one unrelated opt-in RDAP live test skipped. Email Laravel tests passed
(3 tests, 37 assertions); full non-live Laravel suite passed (78 tests,
609 assertions). Existing Pydantic class-config deprecation warning is unrelated.
No browser visual review or optional full local-service integration suite was run.
Pre-existing stored records were not deleted or rewritten; safeguards apply to
new scans and new case captures/stores, including still-valid old signed captures.

Changed files:

- `engine/core/email_scanner.py`, `engine/core/email_auth.py`, `engine/core/email_dns.py`
- `engine/main.py`, `engine/requirements.txt`
- `engine/tests/test_email_scanner.py`, `engine/tests/fixtures/email_pass.eml`,
  `engine/tests/fixtures/email_fail.eml`, `engine/tests/fixtures/email_spoofed.eml`
- `laravel/app/Http/Controllers/ScanController.php`, `laravel/app/Http/Controllers/CaseController.php`
- `laravel/app/Services/EmailScanPrivacy.php`, `laravel/app/Services/CaseReports.php`
- `laravel/resources/views/scan/email.blade.php`, `laravel/resources/views/scan/result.blade.php`
- `laravel/resources/views/components/email-analysis.blade.php`,
  `laravel/resources/views/components/save-case.blade.php`
- `laravel/lang/en/email.php`, `laravel/lang/ar/email.php`
- `laravel/tests/Feature/EmailAnalysisTest.php`, `README.md`, `docs/EMAIL_DESIGN.md`
