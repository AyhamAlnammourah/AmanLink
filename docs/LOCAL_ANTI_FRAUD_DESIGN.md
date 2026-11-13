# Local anti-fraud guidance (2026-11-13)

Basis: CBJ fraud guidance warns against sharing PIN/password/OTP; Jordan's TRC
beneficiary page covers telecom/postal complaints and scam SMS. Rules are local,
explainable heuristics, not a classifier or sender authentication.

- https://www.cbj.gov.jo/ebv4.0/root_storage/ar/eb_list_page/دليل_الاحتيال_المالي.pdf
- https://bankofjordan.com/ar/information-security
- https://trc.gov.jo/AR/ListDetails/المستفيدون/1248/1
- https://www.psd.gov.jo/ar-jo/الإدارات-والوحدات/إدارة-البحث-الجنائي/وحدة-مكافحة-الجرائم-الإلكترونية/

Six versioned JSON packs cover parcel fees, banking/e-wallets, telecom,
government, prizes and jobs. Topic/brand mentions alone do not indicate fraud.
Rules require a risky request/pressure/payment combination, preserve original
message offsets, support Arabic normalization and avoid negated warning advice.
Missing/malformed pack data is explicitly inconclusive. Packs share the existing
message/SMS engine; no external provider is invoked and no duplicate classifier.

The call questionnaire uses categorical selections only (claimed sector,
requested action, pressure, credential/remote-access requests). Never request
the actual caller number, password, code or a call recording. A separate bank
selector retrieves only verified directory contacts and never authenticates a
caller. Results remain request-only; do not add call answers to history/cases.

Every result receives a severity-sensitive response panel. If money was lost,
bank/payment-provider contact comes first, reporting second. Directory records,
not hard-coded phone numbers, supply bank/PSD/TRC channels. Missing/expired or
unverified contacts are unavailable, never guessed. Verify official sources
before publishing any reporting contact; stale channels require renewed review.

For bank/government/telecom involvement, show a plain warning not to give a
caller or SMS sender passwords, card security details, OTP or CVV. Legitimate
services can ask users to enter codes in their own known app; this banner means
never relay secrets to the person contacting you, not that codes never exist.
Matched directory context is partial reassurance only; caller ID can be spoofed.

Read-aloud is explicit browser SpeechSynthesis, Arabic language/voice when
available, no cloud SDK, no automatic reading of private message/call inputs.
Permission/voice availability is reported accessibly. Preserve existing result
read buttons and no-store responses. All added UI/evidence is Arabic/English.

## Source review and publication

The TRC first-party beneficiary page was read on 2026-11-13. It lists complaint
number 117000 and explains provider-first escalation for telecom/postal services.
The directory contains that number and the reviewed complaint-instructions page,
not a promise that a live call/form will succeed or that TRC handles every fraud.
The linked complaint portal timed out, so no claim of its availability is made.

PSD's own unit/necessary-phone pages returned HTTP 451 when checked directly
with TLS enabled; the research browser also could not retrieve them. Third-party
copies quote several different contact numbers/emails. None were accepted as a
current first-party verification. `report-psd` remains needs-review with no phone,
email or reporting channel published. The UI explicitly explains this gap and
suggests checking the authority directly or visiting a police station. No access
restriction or TLS verification was bypassed.

`data/entities/reporting_channels_verified.json` records the source-check date,
TRC facts and PSD unavailability. `AntiFraudReportingSeeder` is a separate,
atomic, idempotent import. It uses the already-authorized verified Google admin
as the operator, publishes TRC only while that source review is within 30 days,
preserves the actual review date, never impersonates a new admin, and never
overwrites owner corrections. It does not automatically approve PSD. On a new
installation without an eligible admin, records remain unapproved for manual
review. Reporting panels require approved directory channels reviewed within
90 days; normal directory maintenance does not renew that review date.

To install the reviewed contacts (already run on this local installation):

```powershell
# From laravel/
php artisan db:seed --class=Database\Seeders\AntiFraudReportingSeeder --force
```

Source review was performed for this task; the operator account identifies the
authorized import, not an independent human audit. Directory administrators must
recheck contacts before future republication. No bank numbers were seeded: the
call page lists only banks/phones that the owner has actually approved. If none
exist it explains how to use the known bank app/card number without guessing.

## Implementation and privacy

- `/call` GET/POST is public and CSRF-protected, rate-limited, and no-store.
  Arabic/English links work without login. Answers are enums/booleans, unknown
  input fields are discarded, and validation does not flash answers to sessions.
  The result is request-only: no scan history, cases, recordings, phone number,
  credit charge or family notification is created for a call questionnaire.
- `App\Services\Scan\VishingScan` returns the same ScanResultData boundary as
  other scans. Python `core/vishing.py` uses `data/vishing_rules.json`; it never
  authenticates a caller or queries an external provider. Unknown/malformed rules
  or answers remain explicitly inconclusive. The new `/scan/vishing` endpoint
  retains the existing private engine-secret protection.
- `core/local_fraud.py` loads six JSON packs in `engine/data/local_packs/`.
  Message Lab and SMS reuse it through the existing analyzer. Negated advice and
  common first-person future notifications are suppressed. Original offsets,
  observed signals, bilingual explanations and pack hashes are returned; source
  fingerprints include the new configuration. Sector context alone never raises
  a verdict. History retains coarse sector metadata only, not message text.
- `FraudAdvice` composes advice and current directory contacts without changing
  verdicts. The shared scan/history renderer, call results, saved cases and phone
  results use it. Bank/government/telecom claims, observed structured sectors and
  approved domain context trigger the secret-sharing banner. It is not a promise
  that all obfuscated brand mentions can be recognized.
- The response panel has severity-specific steps and file/link/breach-specific
  critical actions. A native disclosure puts bank contact first and reporting
  second when money is lost; it opens on a reported loss. UI never submits a
  police/regulator report or places a phone call on the user's behalf.
- `fraud-speech.mjs` reads only public advice, not questionnaire answers, account
  data or message contents. Only local device voices are selected. Missing
  Arabic voices and browser failures are explicit; no remote voice fallback,
  cloud SDK, recording, result storage or automatic reading is introduced.

## Changed files

- Engine: local_fraud.py, vishing.py, message_analyzer.py, main.py, provenance.py;
  six local pack JSONs and vishing_rules.json; tests/test_local_fraud.py.
- Laravel: VishingScan, FraudAdvice, CallController; ScanPresentation,
  MessagePrivacy, SmsScan, MessageScan, ScanRecorder, CaseController and the phone
  action in SafetyController; routes/bootstrap input-flash exclusions.
- Bilingual fraud.php; call/result/advice views, shared experience/case/phone
  result integration and navigation; fraud-speech.mjs.
- AntiFraudReportingSeeder, reviewed-source JSON, LocalAntiFraudTest and browser
  speech tests; README and this note. No migration, `.env`, APP_KEY or engine
  shared-secret change was required.

## Test commands and limits

```powershell
# engine/
.\venv\Scripts\python.exe -m unittest discover -s tests
# laravel/
php vendor/bin/phpunit --exclude-group live-engine
# repository root, after starting disposable PostgreSQL
docker compose up -d --wait postgres
docker compose run --rm phpunit
node --test laravel/tests/browser/fraud-speech.test.mjs
```

Tests use synthetic examples for every pack: warning and benign Arabic/English
texts, negated safety advice, missing configuration, original spans, secret
requests and pressure. PHP covers questionnaire privacy, no history, source-only
bank lookup, banner context, severity/type-specific advice and no renewal of
reporting verification dates. Node tests cover local Arabic voice selection,
missing/remote-only voices and browser speech failure.

Rules are conservative guidance, not an empirically calibrated fraud probability.
Complex quotations, dialect, indirect wording, mixed languages and official
brand variants can be misread or missed. No real-world accuracy claim is made.
The existing Evaluation Lab can rerun the labeled synthetic benchmark; earlier
benchmark artifacts predate these new source fingerprints. No manual audio,
screen-reader or physical-device session was performed during this task.

## Verification results

- SQLite full PHPUnit suite: **127 tests / 1,336 assertions**, passing.
- PostgreSQL full suite: **127 tests / 1,983 assertions**, passing; final focused
  anti-fraud checks: **5 tests / 57 assertions**, passing.
- Python full suite: **167 tests**, OK with one optional live RDAP test skipped.
- All existing/new Node browser-unit tests: **11 passing** (3 for advice speech);
  new module syntax check passed.
- A harmless synthetic call reached the running local engine successfully;
  no history record, external intelligence request or credit charge was made.
- Local importer result: TRC verified with two eligible reporting channels;
  PSD needs-review and no published channel. No bank numbers were fabricated.
- PHPUnit excludes the opt-in live-engine group. No live call/report was made
  to a bank, regulator or police. Test PostgreSQL containers were removed afterward.

Manual check: open `/call?lang=ar`, select claimed bank + OTP request, choose
pressure and optionally a loss. Confirm the risk/explanation and bank-first order.
Use Profile/Settings to choose expert/normal and scan a message with bank wording;
the safety banner and response panel should remain available in both modes.
Activate read-aloud explicitly; devices without local Arabic voices show an
unavailable notice. Curate real bank numbers and review PSD contacts through
`/admin/directory` before making them available to users.
