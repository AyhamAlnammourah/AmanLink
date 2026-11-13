# Offline weighted link rules / قواعد الروابط المحلية

Research basis (reviewed 2026-11-12): lexical URL length, separators, digits,
subdomains, sensitive words and brand placement are useful features in URL
phishing research. This does not validate hand-chosen weights or imply the
accuracy of the research's trained models for AmanLink.

- https://www.mdpi.com/1999-5903/13/6/154
- https://www.unicode.org/reports/tr39/
- https://publicsuffix.org/list/
- https://about.google/ (links to google.com)
- https://www.paypal.com/

Keep PSL extraction offline. Compute lexical/host-string features only; never
resolve DNS, retrieve age or visit submitted links. Those network host features
are explicitly not_performed. An official-domain match is not a safety exemption:
compromised legitimate sites and malicious paths can still exist.

Configurable JSON contains thresholds, weights, suspicious TLDs and known
shorteners. Counts are observations, not maliciousness proofs. Low-value lexical
features require accumulation; brand in a foreign path/subdomain is stronger but
may be documentation, news or legitimate federation. Userinfo and executable/data
schemes are explicit hazards, never executed or submitted to reputation providers.
URL userinfo is removed from returned values so credentials are never displayed
or forwarded. Ordinary percent-encoded paths/queries are not an obfuscation signal.

IDN/punycode presence alone has zero weight. Use a vendored Unicode confusables
mapping (source/version/hash recorded) for skeleton comparisons against sourced
official domains, and Levenshtein distance for likely ASCII label typos. This is
a heuristic subset of UTS #39, not a claim of complete Unicode spoof detection.
Use exact token boundaries, known official-domain exclusions per entity and
registered-domain boundaries to avoid substring and PSL errors. No brand website
is fetched while scanning; the small initial registry is documented reference
data, not a hard-coded scanner verdict. Coverage is incomplete.

The official_entities table does not currently exist. Prepare a read-only Laravel
adapter for a future explicit contract: name, official_domains (JSON list),
verified_at, is_active; optional aliases (JSON list). Only active verified rows
are forwarded in a bounded protected X-Official-Entities header; no schema changes
or records are created. Missing/unsupported table schemas fall back to the sourced
local registry, with registry provenance in the response. Engine request-local
context supplies the same entities to link, email, QR and message reuse. No direct
engine reads of the application's SQLite database.

Every signal has id, numeric weight, Arabic/English explanation and a source.
Return the score, configured thresholds, features, registry provenance and
limitations. Risk is a transparent rule sum, not a probability or trained ML
classifier. External provider indicators may raise the final result separately;
the local score is unchanged and its verdict remains visible. Preserve response
fields/hooks and show the weighted evidence in results. Persist only existing
scan metadata; no raw URLs or credentials in new lexical evidence storage.

الفحص محلي قائم على قواعد موزونة، وليس نموذجًا مدرّبًا. الأوزان تقديرية
وليست احتمالات. لا تُزار الروابط ولا يُفحص DNS أو عمر النطاق. وجود IDN أو
كلمة شائعة وحده لا يثبت الاحتيال، كما لا يضمن غياب المؤشرات الأمان.

## Configuration and limits / الضبط والحدود

Edit `engine/data/link_rules.json` and restart the engine to reload its process
cache. Defaults: use_caution >= 3, potential_threat >= 10. The JSON lists every
weight and feature threshold. These are reviewable policy choices, not calibrated
coefficients or probabilities. Indicators inherit the combined local severity for
caller compatibility; their contribution is their individual displayed weight.
Host hyphen/digit counts use decoded Unicode so punycode encoding is not itself
a warning. URL-wide counts describe the submitted string. IDN/script mixing has
zero default weight without a specific reference-domain resemblance.

The initial sourced reference covers Google and PayPal only. Matching those
domains does not establish safety. Future active verified database entries extend
coverage and override same-named entities; no production table is created. PSL
and Unicode snapshots need maintenance. Unknown suffixes have limited domain
interpretation. Full UTS #39 conformance, transposition distance, noncanonical
numeric-IP browser parsing and network ownership checks are not claimed.

Responses include config/reference SHA-256 identifiers; source fingerprints also
include rule configuration and vendored Unicode 18.0.0 confusables/provenance.
The Unicode license is included. No credentials or submitted values are included
in those fingerprints. Ordinary path/query encoding is not a risk feature.

## Testing / الاختبار

From `engine/`:

```powershell
.\venv\Scripts\python.exe -B -m unittest discover -s tests -p test_weighted_links.py -v
.\venv\Scripts\python.exe -B -m unittest discover -s tests
```

From `laravel/`:

```powershell
php vendor/bin/phpunit --filter WeightedLinkTest
php vendor/bin/phpunit --exclude-group live-engine
```

2026-11-12: 13 new Python tests passed. Full engine suite: 118 tests, OK with one
unrelated optional RDAP live test skipped. Four new PHPUnit tests passed; full
non-live Laravel suite: 87 tests, 680 assertions, OK. Tests cover benign supplied
domains, normal encoding, benign IDNs, synthetic lookalikes, counts/thresholds,
config errors, forbidden network calls, credential removal, provider merging and
registry isolation. Future table schemas exist only in isolated test SQLite.
IDNA was already installed and is now an explicit dependency. No browser visual
review or full optional local-service integration was run. No user credentials,
environment files, migrations or actual user records were changed.

Manual: submit google.com and jordanpost.com.jo without external consent; check
the score and evidence. Review the JSON configuration and use only synthetic
phishing-like inputs for comparison. Inspect the Arabic/English weighted evidence
and verify that the displayed local score remains distinct from provider results.

## Changed files / الملفات المعدّلة

- `engine/core/link_scanner.py`, `engine/core/link_identity.py`, `engine/core/provenance.py`,
  `engine/core/email_scanner.py`, `engine/main.py`, `engine/requirements.txt`
- `engine/data/link_rules.json`, `engine/data/confusables.txt`,
  `engine/data/confusables.provenance.json`, `engine/data/UNICODE_LICENSE.txt`
- `engine/tests/test_link_scanner.py`, `engine/tests/test_weighted_links.py`
- `laravel/app/Services/OfficialEntities.php`, `laravel/app/Services/EngineClient.php`
- `laravel/resources/views/components/link-evidence.blade.php`, `laravel/resources/views/scan/result.blade.php`
- `laravel/lang/en/link.php`, `laravel/lang/ar/link.php`, `laravel/tests/Feature/WeightedLinkTest.php`
- `README.md`, `docs/LINK_RULES_DESIGN.md`
