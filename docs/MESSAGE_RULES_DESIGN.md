# Arabic/Jordanian and English message triage / تحليل الرسائل

Basis reviewed 2026-11-12: Jordan's Central Bank warns against unsolicited
requests for account/card details or OTPs, and NCSC describes impersonation,
prizes and financial-aid lures in SMS/social messages. NIST phishing guidance
describes urgency, requests for sensitive information and funds transfers.
These sources motivate signals, not proof or numerical accuracy claims.

- https://www.cbj.gov.jo/Ar/newsdetails/اعلان_صادر_عن_البنك_المركزي_-__تحذير_صادر_عن_البنك_المركزي_الأردني
- https://ncsc.jo/Ar/NewsDetails/ncsc_psd_warning_messages
- https://www.nist.gov/itl/smallbusinesscyber/guidance-topic/phishing
- https://www.unicode.org/reports/tr15/

Normalize a request-only matching copy with per-character original span mapping:
remove Arabic combining marks/tatweel, map alef variants, Arabic/Persian digits,
presentation-form compatibility expansions and case folding. Never replace the
displayed original. Offsets are zero-based Unicode code-point, end-exclusive,
not UTF-16 byte offsets. Order evidence by identity -> pressure -> action ->
destination, keeping original offsets within each stage. Highlight using a
separate spatial union of validated spans so stage ordering cannot lose text.

Rules and contextual combinations live in hot-reloaded JSON; they are fixed
rules, not a trained classifier. Include Jordanian request forms, negated advice,
OTP/CVV/password sharing, delivery fees, bank/telecom/government claims, prizes,
job offers, payment links and suspension threats. A claim or keyword alone is
not identity verification. False positives/negatives remain possible, especially
quoted warnings, mixed language, obfuscation and local dialect variations.

Reuse offline URL analysis and the request-scoped official entity registry.
Compare a mentioned entity only to its verified domains and optional official
phone list. Missing phone references mean unavailable comparison, never a made-up
non-official finding. Normalize Jordanian local phone syntax for comparison;
never call numbers or visit links. No database tables or verification records
are created. Extend the existing read-only future table contract with optional
official_phones JSON. Default reference coverage remains limited.

Gemini is an optional, separately labeled external opinion, consent-gated in
the integration and both message/SMS endpoints. Validate JSON/schema and exact
supporting quotes; a claimed high-confidence result cannot fabricate evidence
or authenticate the sender. Missing/malformed/provider-failed results are explicit
inconclusive states. Preserve local rule results when merging. No request text,
quotes, phones, destinations or provider prose may be persisted, including private
cases. Reports retain counts/status and generic summaries only.

Create 120 unique synthetic messages: 60 Arabic/Jordanian, 60 English, with 30
phishing-like and 30 benign per language. Include hard benign payment/urgency/job
cases. No real user messages or actual malicious destinations. Labels are authored
for this task, not externally adjudicated; the same author wrote rules and data,
so this is a development regression benchmark, not an independent validation set.
Run the existing Evaluation Lab core and expose the bundled benchmark in its UI,
reporting red-only and red-or-yellow precision/recall separately by language.
Persist/export metrics and IDs only, never sample texts. Do not tune labels to
inflate metrics or claim synthetic scores establish real-world effectiveness.

لا يتحقق هذا الفحص من هوية المرسل. ترتيب الأدلة تفسيري وليس إثباتًا لسلسلة
احتيال. البيانات الاصطناعية للاختبار والتطوير فقط، ولا تثبت دقة واقعية.

## Configuration and privacy / الضبط والخصوصية

Edit `engine/data/message_rules.json`; mtime/size changes reload on the next
request without code edits or restart. Invalid configuration is inconclusive.
Rule fingerprints refresh when source/config files change. The normalization
copy and maps exist only for the request. Future official_phones values use
canonical ASCII digit strings (optional leading +); Jordanian local 07/06 and
international +/00 syntax are normalized for comparison, not ownership lookup.

Gemini returns strictly validated JSON, bilingual fields and exact quotes from
the first 2,000 original characters. Unsupported positive claims become
inconclusive. Free provider narrative is discarded rather than repeated as a
sender-identity claim. Local evidence and local verdict remain separately
available. The existing Gemini model endpoint was retained; live model/key
availability was not tested. Reference coverage begins with Google/PayPal and
verified database additions; no official phone numbers are invented.

New SMS/message history and case captures retain counts/status and generic
summaries, not quotes, phone numbers, destinations or provider prose. Still-valid
old captures are scrubbed again before new storage. Existing saved records were
not deleted or rewritten. Highlight spans are unioned in spatial order for
rendering even though the explanatory evidence is sorted by stage.

## Evaluation Lab results / نتائج مختبر التقييم

The actual protected `/internal/evaluate/messages-benchmark` endpoint was run
in-process, without external APIs. Its computed report is
`docs/MESSAGE_BENCHMARK.json`; it includes source/dataset fingerprints, IDs,
predictions, confusion matrices and metrics, never original text. CSV/JSON
fixtures under `engine/tests/data/` contain identical authored examples.

Combined rules, 120 synthetic messages (60 phishing-like / 60 benign):

| Positive policy | TP | FP | FN | TN | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Red only | 51 | 0 | 9 | 60 | 100.0% | 85.0% |
| Red or yellow | 54 | 14 | 6 | 46 | 79.4% | 90.0% |

| Language group | Red-only precision / recall | Red-or-yellow precision / recall |
| --- | --- | --- |
| Arabic/Jordanian (60) | 100.0% / 80.0% | 80.6% / 83.3% |
| English (60) | 100.0% / 90.0% | 78.4% / 96.7% |

Language groups use Arabic-letter presence, not a trained language detector.
These are development results on co-authored synthetic examples, not evidence
of deployment performance. Red-only misses nine labeled cases; including caution
adds fourteen false positives. The labels were not changed to improve scores.
Text-only and URL-only ablations and undefined/null metrics are in the report.

In `/admin/evaluation`, use the new 120-message benchmark button (administrator
only) or download its CSV. Running it saves only the report through the existing
Evaluation Lab workflow. No run was inserted into the actual user database during
development; the exported endpoint report is available in this repository.

## How to test / الاختبارات

From `engine/`:

```powershell
.\venv\Scripts\python.exe -B -m unittest discover -s tests -p test_message_rules.py -v
.\venv\Scripts\python.exe -B -m unittest discover -s tests
```

From `laravel/`:

```powershell
php vendor/bin/phpunit --filter MessageRulesTest
php vendor/bin/phpunit --exclude-group live-engine
```

Full suites: 141 Python tests OK (one unrelated optional RDAP live test skipped),
94 Laravel tests / 734 assertions OK. Final targeted checks: 10 new Python tests
OK; 22 relevant Laravel tests / 156 assertions OK after the final SMS form and
speech/incident-control updates. Tests cover normalization/emoji offsets,
overlap union, contextual negation, requested categories, reference mismatches,
missing phone coverage, hot reload/fingerprints, strict mocked Gemini JSON,
consent gates, privacy-safe cases/history, admin-only benchmark routes and CSV
parity. No real user messages or live Gemini calls; no browser visual review.

## Changed files / الملفات المعدّلة

- `engine/data/message_rules.json`
- `engine/core/message_analyzer.py`, `engine/core/message_normalization.py`,
  `engine/core/message_ai.py`, `engine/core/link_identity.py`,
  `engine/core/evaluation.py`, `engine/core/provenance.py`
- `engine/external/gemini_messages.py`, `engine/external/apis.py`, `engine/main.py`
- `engine/tests/test_message_rules.py`, `engine/tests/test_sms_explainability.py`,
  `engine/tests/data/messages_synthetic.csv`, `engine/tests/data/messages_synthetic.json`,
  `engine/tests/data/README.md`
- `laravel/app/Services/MessageHighlights.php`, `laravel/app/Services/MessagePrivacy.php`,
  `laravel/app/Services/OfficialEntities.php`, `laravel/app/Services/CaseReports.php`
- `laravel/app/Http/Controllers/MessageController.php`,
  `laravel/app/Http/Controllers/ScanController.php`,
  `laravel/app/Http/Controllers/CaseController.php`,
  `laravel/app/Http/Controllers/EvaluationController.php`, `laravel/routes/web.php`
- `laravel/resources/views/components/message-evidence.blade.php`,
  `laravel/resources/views/components/save-case.blade.php`,
  `laravel/resources/views/message/index.blade.php`, `laravel/resources/views/message/result.blade.php`,
  `laravel/resources/views/scan/sms.blade.php`, `laravel/resources/views/scan/result.blade.php`,
  `laravel/resources/views/evaluation/index.blade.php`, `laravel/resources/views/evaluation/show.blade.php`
- `laravel/lang/en/message.php`, `laravel/lang/ar/message.php`,
  `laravel/tests/Feature/MessageRulesTest.php`, `laravel/tests/Feature/ReportsAndEvaluationTest.php`
- `README.md`, `docs/MESSAGE_RULES_DESIGN.md`, `docs/MESSAGE_BENCHMARK.json`
