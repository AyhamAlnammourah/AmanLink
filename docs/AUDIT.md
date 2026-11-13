# AmanLink scanner audit / تدقيق فاحصات AmanLink

Audit date: 2026-11-11, Asia/Amman. This is a read-only implementation audit. The requested report is the only intended source-tree change.

## Findings and classification / النتائج والتصنيف

الفاحصات تنفّذ عمليات فعلية، لكن بعضها لا يحقق جميع الادعاءات التي تعرضها النتائج. لم أجد توليدًا عشوائيًا للأحكام أو بيانات مزوّدين تجريبية داخل مسارات الفحص الإنتاجية. أخطر مشكلة مثبتة هي قبول ترويسات مصادقة بريد مرفوعة وكأنها تحقق تشفيري فعلي. توجد أيضًا أخطاء في تمثيل عدم توفر المزوّدين.

| Scanner | Class | Evidence and interpretation |
| --- | --- | --- |
| link | REAL | Actual address parsing and structural rules, optional real reputation requests. engine/core/link_scanner.py:34; engine/main.py:229 |
| file | REAL | Actual hashing, signature/filename checks and optional real hash lookup. Bounded inspection, not antivirus equivalence. engine/core/file_scanner.py:10; engine/core/file_signatures.py:8 |
| sms | REAL | Actual Arabic/English rules, quotes and local visible-URL checks. Optional Gemini is external model inference. engine/core/sms_scanner.py:5; engine/core/message_analyzer.py:19 |
| qr | PARTIAL | Actual decoding, but incomplete external URL coverage, raw/normalized URL inconsistencies and first-symbol-only inspection. engine/core/qr_scanner.py:7; engine/main.py:345 |
| domain | PARTIAL | Actual WHOIS request, but fragile input/date handling and availability/deadline gaps. engine/core/domain_scanner.py:22,45,71 |
| email | PARTIAL | Actual header parsing, but no independent SPF/DKIM/DMARC verification despite verification claims. engine/core/email_scanner.py:90,131 |
| breach | PARTIAL | Actual HIBP adapter, but no local breach detection and incorrect completed-check metadata. engine/main.py:389,429 |

REAL means the stated bounded operation is implemented from the input. PARTIAL means a material advertised behavior or coverage representation is incomplete. FAKE would mean fabricated results substitute for the operation. None of the seven is wholly FAKE under this definition. REAL is not an accuracy or policy-compliance certification.

## Method and scope / المنهج والحدود

Inspected the requested scanner files, engine/external/apis.py and Laravel ScanController, plus FastAPI orchestration and their relevant supporting core modules. There is no core/breach_scanner.py; that scanner is implemented directly in main.py.

Executed three synthetic inputs per scanner by directly calling the actual FastAPI endpoint functions in-process. This exercised their real core functions, consent branches and merge logic. It bypassed HTTP authentication/middleware, browser forms and live Laravel-to-engine transport.

Inputs were reserved example domains, inert file bytes, synthetic messages/headers and actual QR images generated in memory. No real malware or user records were used. No fixture files were persisted.

The harness used configuration constructed with _env_file=None and blank provider overrides in memory. It did not load credential files, edit .env or security keys, or use configured provider keys. Socket connections, DNS lookups and subprocess launches were blocked by a Python audit hook. The asyncio loop was created before installing the guard because Windows uses a loopback wakeup socket internally. No vendor response or WHOIS record was fabricated.

All WHOIS cases attempted actual connections and encountered the guard's real PermissionError. Their results demonstrate failure handling, not successful WHOIS analysis. Missing provider configuration likewise exercises real adapter behavior. No live vendor reputation result was obtained.

Recorded JSON below is a projection of actual returned responses, retaining verdict, summary, every indicator and selected metadata. Raw headers and decoded payloads are omitted. Timings are single observations excluding QR generation, not performance benchmarks. The reproduction block documents exact synthetic inputs.

Research basis is source inspection and these executions. No threat-accuracy claim, live-provider validation or malware corpus assessment is implied. Engine source fingerprint: 268e1a94f4d497ad6a359155ec5f6df636fa37d310c3d6964c354d38cc557391. Provenance computes this from core modules, external/apis.py and main.py at engine/core/provenance.py:8. Its fixed engine release/schema constants are version identifiers, not fake results.

## Shared architecture, error handling and privacy / البنية والأخطاء والخصوصية

References abbreviated as ScanController.php throughout this report refer to laravel/app/Http/Controllers/ScanController.php.

Laravel validates input, forwards JSON/multipart to FastAPI, then saves brief results. The common checker validates top-level summary, verdict enum, indicators and details types, but not every evidence item's fields. Engine HTTP failures become friendly 502 pages; connection/other exceptions become 503. The Laravel failure log records the exception class only. ScanController.php:47,67.

EngineClient applies a 5-second connection timeout and shared-secret/per-request provider-configuration headers. FastAPI authenticates protected endpoints and restores provider context after requests. No disabled TLS verification was found in this audited scan path; OAuth itself was outside scope. laravel/app/Services/EngineClient.php:10,23; engine/main.py:54.

The only verdicts are potential_threat, use_caution and no_warning. Invalid input, dependency absence, provider failures and actual risk usually share use_caution. A uniform machine-readable availability/completeness status is absent. Most indicators contain English-only label/detail/severity, without structured source and Arabic/English explanations. SMS adds quote/origin evidence but does not satisfy that common bilingual schema. engine/core/models.py:16,22,29; engine/core/message_analyzer.py:26.

Aggregation takes the highest severity and defaults to no_warning without red/yellow evidence. This is rule aggregation, not trained classification. Missing services can therefore change a benign-looking item into a yellow suspiciousness summary. engine/core/models.py:53; engine/main.py:313,322.

The external helper functions accept no consent argument. Consent is checked by endpoint callers, not inside the helpers. Future reuse must preserve that boundary. engine/external/apis.py:20,74,209,323.

**Privacy finding.** The history allowlist excludes full message/file/QR payloads but includes sender address, Reply-To and Received-SPF. Raw email-derived strings can therefore be persisted as details. engine/core/email_scanner.py:56,98; ScanController.php:90,93,351.

An adjacent relevant path captures a redacted full result for explicit case saving and stores an encrypted snapshot. TechnicalResponse removes secret-like keys but not all_headers, extracted_data, email or message quotes, nor secrets embedded inside arbitrary string values. Case saving can therefore persist raw headers, QR URLs or message excerpts despite the new project prohibition. Encryption and case consent do not resolve that prohibition. This finding is from source tracing, not writing to the user database. laravel/app/Services/CaseReports.php:10; laravel/app/Services/TechnicalResponse.php:7; laravel/app/Http/Controllers/CaseController.php:43; laravel/app/Models/ScanCase.php:9.

Provider exception handlers return generic error text. WHOIS and email parse handlers interpolate raw exceptions; sanitize these to prevent unintended diagnostics disclosure. No real secret exposure was observed in the synthetic cases. engine/external/apis.py:63,139; engine/core/domain_scanner.py:46; engine/core/email_scanner.py:31.

## 1. Link / الروابط

**Actual behavior.** Validates scheme/host/port/IDNA, infers HTTPS for bare domains, checks IP hosts, known shorteners, selected TLDs, authority @, excessive subdomains, encoded authority delimiters, brand subdomains and length. Bundled public suffix data is used without downloading. It never visits the target, verifies TLS, resolves redirects or inspects rendered content. engine/core/link_scanner.py:14,48,82,145,188.

**Hard-coded/placeholder/random/simulated results.** Shortener/TLD/brand sets and canned summaries are actual rule definitions/templates. No random or simulated verdict branch was found. An IP alone is red; the lists and thresholds are not accuracy-calibrated. engine/core/link_scanner.py:18,26,90,177.

**Errors.** Invalid addresses return yellow plus input_valid=false. The empty core-input early return lacks that flag, although actual HTTP input is constrained to nonempty text by Pydantic. engine/core/link_scanner.py:38,68; engine/main.py:98,233.

**External calls and consent.** Opt-in sends the normalized full URL to Safe Browsing and submits it to VT, then reads the analysis once. Laravel defaults consent false; the form names both providers. ScanController.php:128,138; engine/main.py:239; engine/external/apis.py:29,85; laravel/resources/views/scan/link.blade.php:23.

**Timeouts.** Laravel 30 seconds, connect 5. Safe Browsing httpx timeout=10; VT timeout=15 on each of two sequential requests. SB/VT start concurrently with asyncio.gather, but the VT path can outlive Laravel's wait. httpx settings are phase timeout settings, not complete job deadlines. ScanController.php:135; engine/main.py:241; engine/external/apis.py:44,85,104.

**Known bugs.** Completed VT reports with missing stats default counts to zero and can produce Clean (0 engines). Pending analysis is correctly yellow but not polled/retried. external_apis_used is populated from consent even if keys are absent; error-only contributions can yield a URL-suspicion summary. @ Redirect Detected describes authority userinfo, not an observed redirect. engine/external/apis.py:112,115; engine/main.py:251,253; engine/core/link_scanner.py:119.

**Existing tests.** engine/tests/test_link_scanner.py:9–66 tests bare/protocol-relative addresses, scheme case, deceptive authority, suffixes, ordinary encoding, invalid input and no local network. engine/tests/test_scan_endpoints.py:29,47,64,71,78 tests merge, consent, normalized submissions and HTTP wording. laravel/tests/Feature/AuthenticationTest.php:151,169,178,187 covers bridge errors. Missing vendor-schema/deadline tests; provider doubles do not validate live availability.

## 2. File / الملفات

**Actual behavior.** Computes SHA-256, checks magic signatures and ZIP member names, compares extension/content, and flags code-capable/disguised filenames. It neither executes files nor extracts archive members to disk. engine/core/file_scanner.py:10; engine/core/file_signatures.py:8,28.

**Hard-coded/placeholder/random/simulated results.** Signature and extension tables are actual rules. No local malware dataset, sandbox simulation or random verdict was found. The fixed hash-success indicator corresponds to actual hashing in returned details. engine/core/file_scanner.py:15,24,29.

**Errors.** Empty/>16 MB input is yellow without a hash; malformed ZIP-like data is unverified. Unexpected signature-parser errors are not universally caught. engine/core/file_scanner.py:11; engine/core/file_signatures.py:37; engine/main.py:271.

**External calls and consent.** Only SHA-256 goes to VT with opt-in. File content crosses browser/Laravel/internal-engine boundaries but is not uploaded to VT by this implementation. ScanController.php:166,176; engine/main.py:279; engine/external/apis.py:147; laravel/resources/views/scan/file.blade.php:29.

**Timeouts.** Laravel 60 seconds, connect 5, VT httpx 15. Read bounded to 16 MB+1. Signature work is in a thread without an application-wide job deadline. ScanController.php:173; engine/main.py:271,276; engine/external/apis.py:158.

**Known bugs/limits.** A prefix is not format-integrity validation; F3 identifies inert truncated data as PDF. Ordinary plain text becomes yellow due to unsupported signatures. VT 404 yields no_warning with explanatory no-report text rather than a separate unavailable/not-seen status. Empty 200 stats can also produce Clean (0 engines); any malicious count is described as a confirmed threat, overstating a provider flag. engine/core/file_signatures.py:15; engine/core/file_scanner.py:25; engine/external/apis.py:164,173,183.

**Existing tests.** engine/tests/test_master_features.py:17,26,33 covers disguised executable bytes, harmless naming/size and Office containers. engine/tests/test_scan_endpoints.py:33,47 covers provider merge/consent. Gaps include malformed vendor stats, archive resource pressure and full format validation.

## 3. SMS / الرسائل النصية

**Actual behavior.** Shared Arabic/English message regexes detect pressure, secret sharing, payments and prizes. Some negation is suppressed; composition rules and up to five visible unique URLs contribute evidence. Actual phrases support highlighting. engine/core/sms_scanner.py:5; engine/core/message_analyzer.py:8,22,30,64.

**Hard-coded/placeholder/random/simulated results.** Regex patterns and summaries are the real local detector. No invented AI response or random score was found. Optional Gemini performs external model classification, not a locally trained/calibrated AmanLink classifier. engine/core/message_analyzer.py:69; engine/external/apis.py:218.

**Errors.** HTTP accepts 1–5000 characters; core empty strings can produce no matched signals. Gemini missing-key/no-candidate/malformed/parse/network outcomes become yellow. It validates the JSON boolean and restricts highlighted phrases to input text. A high-confidence model classification can still become red without supporting quotes. engine/main.py:103; engine/external/apis.py:246,277,290,292.

**External calls and consent.** Opt-in sends Gemini a prompt containing only the first 2000 characters. Visible SMS URLs stay local, not automatically submitted to VT/SB. ScanController.php:204,214; engine/main.py:309; engine/external/apis.py:230; laravel/resources/views/scan/sms.blade.php.

**Timeouts.** Laravel 30, connect 5, Gemini httpx 20. Local matching executes synchronously in the async endpoint without its own deadline. ScanController.php:211; engine/main.py:305; engine/external/apis.py:240.

**Known bugs/limits.** S3 becomes suspicious characteristics when the only added issue is a missing Gemini configuration. external_apis_used overstates completed work. No structured Gemini input-truncation coverage field. Laravel tries to persist message_length/urls_found, but the shared allowlist drops both and the analyzer returns links rather than urls_found. Sender identity/hidden targets are unverified. engine/main.py:317,322; engine/external/apis.py:230; ScanController.php:90,224; engine/core/message_analyzer.py:83.

**Existing tests.** engine/tests/test_message_analyzer.py:7 onward covers Arabic requests, OTP advice, offsets, composition, negation, URLs and coverage. engine/tests/test_sms_explainability.py:22,28,44,48,53 covers quoting and Gemini validation/merge. engine/tests/test_scan_endpoints.py:37,47 covers consent. No real-world precision/recall or live model reliability is established.

## 4. QR / رموز QR

**Actual behavior.** PIL accepts bounded still JPEG/PNG/WebP up to 5 MB/20 MP; pyzbar decodes symbols; first decoded payload only is analyzed. HTTP(S)/www uses link rules; Wi-Fi/otpauth gets specialized rules with credentials masked; other payloads become text. engine/core/image_privacy.py:6; engine/core/qr_scanner.py:7; engine/core/qr_payload.py:7.

**Hard-coded/placeholder/random/simulated results.** Actual image bytes are decoded. Protocol/encryption constants and credential-omission strings are parsing/redaction, not invented destinations. No random/simulated decoder was found.

**Errors.** Missing decoder/unreadable/no-code inputs are yellow, with explanatory text. The catch covers ValueError/OSError/ImportError, not all possible decoder errors. Multiple decoded symbols yield a caution about inspecting only the first. engine/core/qr_scanner.py:12,15; engine/core/qr_payload.py:42.

**External calls and consent.** Opt-in for uploaded QR sends an extracted HTTP(S) URL to SB/VT, not the image. The camera/decoded-payload endpoint has no external consent flag and stays local. ScanController.php:247,259,271; engine/main.py:129,345.

**Timeouts.** Laravel upload 30, decoded payload 20, connect 5. Decode runs in a worker with no overall application deadline; SB/VT timeouts match the link path. ScanController.php:251,268; engine/main.py:342,348.

**Known bugs/limits.** Core recognizes www as URL but the endpoint checks raw extracted text for HTTP(S), so Q3 bypasses external providers despite consent. Raw rather than normalized URLs are submitted, without propagating the link input_valid gate. Bare domains/unsupported schemes fall through to no-warning TEXT. pyzbar decode is not filtered to QR symbol types. Final summary is not recomputed after external findings. engine/core/qr_payload.py:11,35,38,39; engine/core/qr_scanner.py:11; engine/main.py:345–361.

**Existing tests.** engine/tests/test_scan_endpoints.py:41,56 covers external merge and no-consent decoding; engine/tests/test_master_features.py:65,73,77 covers Wi-Fi/otpauth masking. engine/tests/test_screenshot_reader.py:17 covers adjacent local extraction. Gaps include www external gating, invalid raw URLs and non-QR barcode filtering.

## 5. Domain / النطاقات

**Actual behavior.** Strips protocol/path/port/www, calls python-whois, then evaluates creation/expiration, registrar, country, nameservers/status and privacy phrases. Under 30 days is red, 30–89 yellow. engine/core/domain_scanner.py:22,43,66,100,110,142.

**Hard-coded/placeholder/random/simulated results.** Age thresholds and privacy phrases are heuristics. Actual dates come from WHOIS; no fabricated registration data or random age was found. The synthetic registrar in an existing test is test-only.

**Errors.** Empty input, missing library, request errors and missing records return yellow. Only import/call errors are guarded; unsupported date/value types can raise afterward. Error text is interpolated. engine/core/domain_scanner.py:14,32,44,55,71.

**External calls and consent.** WHOIS always runs on submission; no user_consent field/checkbox, while the page discloses external public lookup. Decide explicitly whether that disclosed submission meets the project's consent policy. Successful results do not consistently mark external use in common provider metadata. engine/main.py:180,367; ScanController.php:299; laravel/resources/views/scan/domain.blade.php:25.

**Timeouts.** Laravel 30/connect 5. Core passes no timeout. The installed python-whois defaults to 10 seconds per configured timeout argument, but referrals and worker lifetime have no application-wide deadline. engine/venv/Lib/site-packages/whois/__init__.py:33,76; engine/core/domain_scanner.py:45; ScanController.php:305.

**Known bugs/limits.** Splitting strings is not robust IDNA/authority validation. Userinfo, IPv6, malformed hosts and unexpected dates need handling. Young legitimate registrations/privacy services can be overflagged, while old compromised domains can look reassuring. Missing WHOIS cannot distinguish an unregistered domain from unavailable/restricted data. D1–D3 validate failure handling only. engine/core/domain_scanner.py:25,73,81,96,143.

**Existing tests.** engine/tests/test_sms_explainability.py:13 uses a synthetic WHOIS record to test normalized hostname. LiveEngineTest includes a domain path when enabled. Missing dedicated coverage for timeout/referral/date-type/missing-field/IDNA cases.

## 6. Email / البريد الإلكتروني

**Actual behavior.** Parses EML, compares sender/reply/return domains, searches supplied auth header text, checks display-name brands/English subject urgency, returns raw headers. No DNS SPF evaluation, cryptographic DKIM verification or trusted receiving-server boundary exists here. engine/core/email_scanner.py:17,40,67,90,185,205,225.

**Hard-coded/placeholder/random/simulated results.** Brand/urgency lists and templates are actual rules. However, DKIM signature verified — email content is authentic is unsupported by the operation performed. E1 reproduces green authentication on an unsigned message containing arbitrary claimed-pass text. This is an evidence misrepresentation inside a PARTIAL parser, not a wholly fake implementation. engine/core/email_scanner.py:132,136.

**Errors.** Empty input yellow; parser exceptions red and expose raw error text. Parse failure does not prove phishing. Tolerant parsing defects are not examined separately. Endpoint limit 5 MB; Laravel accepts any file rather than specifically EML. engine/core/email_scanner.py:20,28; engine/main.py:380; ScanController.php:335.

**External calls and consent.** Local header analysis only, no vendor API. The internal upload and selected persisted raw email fields remain relevant to privacy. ScanController.php:342,351,93.

**Timeouts.** Laravel 30/connect 5; worker parsing has no own overall deadline beyond bounded input. ScanController.php:341; engine/main.py:382.

**Known bugs/limits.** Forged auth text can make results green; pass wins over fail in combined text. Duplicate headers are flattened in details. Legitimate outsourced Reply-To can become red. Brand checking accepts substrings inside unrelated domains. Missing auth-result strings do not establish absence of a DKIM signature or DNS DMARC policy. Urgency words are English-only. engine/core/email_scanner.py:41,68,95,100,132,154,181,192,207.

**Existing tests.** No dedicated default email-authentication trust-boundary suite was found. laravel/tests/Integration/LiveEngineTest.php:68 includes email when opted in; shared bridge tests test transport/shape, not authentication correctness. E1–E3 provide executed missing-boundary repros.

## 7. Breach / تسرّب البيانات

**Actual behavior.** Email regex validation, consent handling and orchestration live in main.py. Actual breach intelligence is delegated entirely to HIBP. No core/breach_scanner.py exists. engine/main.py:389.

**Hard-coded/placeholder/random/simulated results.** The regex and summaries are fixed templates; positive names/counts derive from the parsed vendor response. No local demo breach list or random matches were found. engine/main.py:393; engine/external/apis.py:366,374.

**Errors.** Invalid format/absent consent/missing key/429/other HTTP/network errors become yellow. HIBP 404 or empty list yields no_warning. A falsey wrong-shape JSON object would also hit the no-breaches branch because schema validation is absent. engine/main.py:395,406; engine/external/apis.py:325,345,352,366.

**External calls and consent.** Opt-in sends the email in the HIBP URL path. Laravel validates email and defaults consent false; brief history stores booleans, not the input address. ScanController.php:370,389; engine/external/apis.py:339; laravel/resources/views/scan/breach.blade.php:21.

**Timeouts.** Laravel 30/connect 5; HIBP httpx 15. No retry/backoff/global provider deadline. ScanController.php:377; engine/external/apis.py:338.

**Known bugs/limits.** checked_externally becomes true even when HIBP is not configured; B2 confirms no network operation. external_apis_used is absent, allowing the generic result page's local-privacy text to misdescribe breach checks. Email URL path interpolation has no explicit escaping; engine validation is looser than Laravel's. Business logic remains in main.py instead of reusable core. engine/main.py:417,429; engine/external/apis.py:340; laravel/resources/views/scan/result.blade.php:116,124.

**Existing tests.** engine/tests/test_scan_endpoints.py:47 covers no-consent HIBP skip with doubles. laravel/tests/Integration/LiveEngineTest.php:68 includes breach when enabled. No default focused HIBP schema/404/429/path-encoding/false-completion suite was found.

## Recorded executions / نتائج التشغيل الفعلية

These are observed responses, not expected or hand-written verdicts. All stored test material is synthetic and reserved for this audit, not actual user content.

| Case | Verdict | Time (ms) | Blocked operations |
| --- | --- | --- | --- |
| L1 bare domain | no_warning | 55.12 | none |
| L2 HTTP address | use_caution | 0.31 | none |
| L3 authority disguise + consent, providers disabled | potential_threat | 0.49 | none |
| F1 ordinary text | use_caution | 48.03 | none |
| F2 real PNG with misleading PDF extension | use_caution | 1.65 | none |
| F3 truncated PDF prefix + consent, provider disabled | use_caution | 1.3 | none |
| S1 English OTP safety advice | no_warning | 3.43 | none |
| S2 Arabic request to share secret | potential_threat | 0.29 | none |
| S3 ordinary reminder + consent, provider disabled | use_caution | 0.19 | none |
| Q1 URL QR | no_warning | 122.75 | none |
| Q2 Wi-Fi QR | no_warning | 24.01 | none |
| Q3 bare www QR + consent, providers disabled | no_warning | 18.21 | none |
| D1 domain | use_caution | 78.02 | socket.connect |
| D2 HTTPS www/path | use_caution | 1.79 | socket.connect |
| D3 subdomain | use_caution | 1.45 | socket.connect |
| E1 unsigned email claims authentication pass | no_warning | 2.72 | none |
| E2 uploaded authentication failure | potential_threat | 2.7 | none |
| E3 legitimate-style outsourced reply handling | potential_threat | 3.77 | none |
| B1 valid address without consent | use_caution | 0.3 | none |
| B2 valid address + consent, provider disabled | use_caution | 0.06 | none |
| B3 mistyped address | use_caution | 0.04 | none |

### L1 bare domain

```json
{
  "scan_type": "link",
  "threat_level": "no_warning",
  "summary": "No immediate red flags detected in local analysis.",
  "indicators": [
    {
      "label": "No Local Red Flags",
      "detail": "No suspicious indicators detected in local analysis. External scanning can provide deeper insights.",
      "severity": "no_warning",
      "flagged_keywords": []
    }
  ],
  "details": {
    "host": "example.com",
    "scheme": "https",
    "scheme_inferred": true,
    "input_valid": true,
    "connection_check": "Not performed",
    "user_consent": false,
    "external_apis_used": []
  }
}
```

### L2 HTTP address

```json
{
  "scan_type": "link",
  "threat_level": "use_caution",
  "summary": "The supplied address uses HTTP. Connection caution applies; no other local warning signs were found.",
  "indicators": [
    {
      "label": "HTTP Address: Connection Caution",
      "detail": "The supplied address explicitly uses unencrypted HTTP. It may redirect to HTTPS, but no connection or redirect was checked. HTTP alone does not establish that a site is phishing.",
      "severity": "use_caution",
      "flagged_keywords": []
    }
  ],
  "details": {
    "host": "library.example.org",
    "scheme": "http",
    "scheme_inferred": false,
    "input_valid": true,
    "connection_check": "Not performed",
    "user_consent": false,
    "external_apis_used": []
  }
}
```

### L3 authority disguise + consent, providers disabled

```json
{
  "scan_type": "link",
  "threat_level": "potential_threat",
  "summary": "This link shows strong indicators of malicious activity.",
  "indicators": [
    {
      "label": "@ Redirect Detected",
      "detail": "The URL contains an '@' symbol in the authority section, which can be used to disguise the real destination.",
      "severity": "potential_threat",
      "flagged_keywords": []
    },
    {
      "label": "Safe Browsing: Not Configured",
      "detail": "Google Safe Browsing API key is not set. Configure SAFE_BROWSING_API_KEY in engine/.env",
      "severity": "use_caution",
      "flagged_keywords": []
    },
    {
      "label": "VirusTotal: Not Configured",
      "detail": "VirusTotal API key is not set. Configure VIRUSTOTAL_API_KEY in engine/.env",
      "severity": "use_caution",
      "flagged_keywords": []
    }
  ],
  "details": {
    "host": "billing.example.net",
    "scheme": "https",
    "scheme_inferred": false,
    "input_valid": true,
    "connection_check": "Not performed",
    "user_consent": true,
    "external_apis_used": [
      "safe_browsing",
      "virustotal"
    ]
  }
}
```

### F1 ordinary text

```json
{
  "scan_type": "file",
  "threat_level": "use_caution",
  "summary": "Review the content signature, filename, and reputation findings before opening. This check does not execute the file or guarantee safety.",
  "indicators": [
    {
      "label": "SHA-256 computed locally",
      "detail": "Only the hash is used for an optional external reputation lookup. File contents are not sent.",
      "severity": "no_warning",
      "flagged_keywords": []
    },
    {
      "label": "Signature coverage limited",
      "detail": "No supported signature verified this format. This is not evidence of malware.",
      "severity": "use_caution",
      "flagged_keywords": []
    }
  ],
  "details": {
    "sha256": "1797929407aa1a40d955e434a4a24ff09e405caa34d506c2ee8e5dde89dabfb7",
    "file_size_bytes": 27,
    "detected_mime": "application/octet-stream",
    "detected_kind": "Unknown / no supported signature",
    "user_consent": false,
    "external_apis_used": []
  }
}
```

### F2 real PNG with misleading PDF extension

```json
{
  "scan_type": "file",
  "threat_level": "use_caution",
  "summary": "Review the content signature, filename, and reputation findings before opening. This check does not execute the file or guarantee safety.",
  "indicators": [
    {
      "label": "Content and extension mismatch",
      "detail": "The bytes match PNG image (image/png), while the name ends in .pdf. Verify the origin before opening.",
      "severity": "use_caution",
      "flagged_keywords": []
    },
    {
      "label": "SHA-256 computed locally",
      "detail": "Only the hash is used for an optional external reputation lookup. File contents are not sent.",
      "severity": "no_warning",
      "flagged_keywords": []
    }
  ],
  "details": {
    "sha256": "e56d54b889f8dae0b9bacf8e3cb38cbaa134cc92c7176b70c405fc4c10aed5ad",
    "file_size_bytes": 92,
    "detected_mime": "image/png",
    "detected_kind": "PNG image",
    "user_consent": false,
    "external_apis_used": []
  }
}
```

### F3 truncated PDF prefix + consent, provider disabled

```json
{
  "scan_type": "file",
  "threat_level": "use_caution",
  "summary": "Review the content signature, filename, and reputation findings before opening. This check does not execute the file or guarantee safety.",
  "indicators": [
    {
      "label": "SHA-256 computed locally",
      "detail": "Only the hash is used for an optional external reputation lookup. File contents are not sent.",
      "severity": "no_warning",
      "flagged_keywords": []
    },
    {
      "label": "VirusTotal: Not Configured",
      "detail": "VirusTotal API key is not set. Configure VIRUSTOTAL_API_KEY in engine/.env",
      "severity": "use_caution",
      "flagged_keywords": []
    }
  ],
  "details": {
    "sha256": "fed3962eedea6dbcaeb2567e839d5850b01367c4b43e4cc58d8328b1d51508f5",
    "file_size_bytes": 56,
    "detected_mime": "application/pdf",
    "detected_kind": "PDF document",
    "user_consent": true,
    "external_apis_used": [
      "virustotal"
    ]
  }
}
```

### S1 English OTP safety advice

```json
{
  "scan_type": "sms",
  "threat_level": "no_warning",
  "summary": "No immediate red flags detected.",
  "indicators": [
    {
      "label": "No matched warning signals",
      "detail": "These checks are limited to message wording and visible URLs. Sender identity, attachments, and hidden click targets were not verified.",
      "severity": "no_warning",
      "flagged_keywords": []
    }
  ],
  "details": {
    "external_apis_used": [],
    "message_length": 69,
    "flagged_keywords": [],
    "user_consent": false
  }
}
```

### S2 Arabic request to share secret

```json
{
  "scan_type": "sms",
  "threat_level": "potential_threat",
  "summary": "This message shows strong indicators of phishing or social engineering.",
  "indicators": [
    {
      "label": "Time pressure",
      "detail": "Observed wording: “فوراً”. Verify the request independently.",
      "severity": "use_caution",
      "flagged_keywords": []
    },
    {
      "label": "Request to share a secret",
      "detail": "Observed wording: “أرسل رمز التحقق”. Verify the request independently.",
      "severity": "potential_threat",
      "flagged_keywords": []
    }
  ],
  "details": {
    "external_apis_used": [],
    "message_length": 39,
    "flagged_keywords": [
      "أرسل رمز التحقق",
      "فوراً"
    ],
    "user_consent": false
  }
}
```

### S3 ordinary reminder + consent, provider disabled

```json
{
  "scan_type": "sms",
  "threat_level": "use_caution",
  "summary": "This message has suspicious characteristics — verify before acting.",
  "indicators": [
    {
      "label": "No matched warning signals",
      "detail": "These checks are limited to message wording and visible URLs. Sender identity, attachments, and hidden click targets were not verified.",
      "severity": "no_warning",
      "flagged_keywords": []
    },
    {
      "label": "Gemini: Not Configured",
      "detail": "Gemini API key is not set. Configure GEMINI_API_KEY in engine/.env",
      "severity": "use_caution",
      "flagged_keywords": []
    }
  ],
  "details": {
    "external_apis_used": [
      "gemini"
    ],
    "message_length": 52,
    "flagged_keywords": [],
    "user_consent": true
  }
}
```

### Q1 URL QR

```json
{
  "scan_type": "qr",
  "threat_level": "no_warning",
  "summary": "QR data analyzed locally. No network was joined and no destination was opened.",
  "indicators": [
    {
      "label": "No Local Red Flags",
      "detail": "No suspicious indicators detected in local analysis. External scanning can provide deeper insights.",
      "severity": "no_warning",
      "flagged_keywords": []
    }
  ],
  "details": {
    "qr_type": "URL",
    "host": "library.example.org",
    "user_consent": false,
    "external_apis_used": []
  }
}
```

### Q2 Wi-Fi QR

```json
{
  "scan_type": "qr",
  "threat_level": "no_warning",
  "summary": "QR data analyzed locally. No network was joined and no destination was opened.",
  "indicators": [
    {
      "label": "Protected Wi-Fi advertised",
      "detail": "Encryption is declared in the QR. The actual access point, owner, and negotiated encryption were not verified.",
      "severity": "no_warning",
      "flagged_keywords": []
    }
  ],
  "details": {
    "qr_type": "WIFI",
    "password_present": true,
    "user_consent": false,
    "external_apis_used": []
  }
}
```

### Q3 bare www QR + consent, providers disabled

```json
{
  "scan_type": "qr",
  "threat_level": "no_warning",
  "summary": "QR data analyzed locally. No network was joined and no destination was opened.",
  "indicators": [
    {
      "label": "No Local Red Flags",
      "detail": "No suspicious indicators detected in local analysis. External scanning can provide deeper insights.",
      "severity": "no_warning",
      "flagged_keywords": []
    }
  ],
  "details": {
    "qr_type": "URL",
    "host": "www.billing.example.net",
    "user_consent": true,
    "external_apis_used": []
  }
}
```

### D1 domain

```json
{
  "scan_type": "domain",
  "threat_level": "use_caution",
  "summary": "Could not retrieve WHOIS data for 'example.com'.",
  "indicators": [
    {
      "label": "WHOIS Lookup Failed",
      "detail": "Error: Audit harness blocked outbound network or subprocess. The domain may not exist or the WHOIS server is unavailable.",
      "severity": "use_caution",
      "flagged_keywords": []
    }
  ],
  "details": {}
}
```

### D2 HTTPS www/path

```json
{
  "scan_type": "domain",
  "threat_level": "use_caution",
  "summary": "Could not retrieve WHOIS data for 'example.org'.",
  "indicators": [
    {
      "label": "WHOIS Lookup Failed",
      "detail": "Error: Audit harness blocked outbound network or subprocess. The domain may not exist or the WHOIS server is unavailable.",
      "severity": "use_caution",
      "flagged_keywords": []
    }
  ],
  "details": {}
}
```

### D3 subdomain

```json
{
  "scan_type": "domain",
  "threat_level": "use_caution",
  "summary": "Could not retrieve WHOIS data for 'library.example.net'.",
  "indicators": [
    {
      "label": "WHOIS Lookup Failed",
      "detail": "Error: Audit harness blocked outbound network or subprocess. The domain may not exist or the WHOIS server is unavailable.",
      "severity": "use_caution",
      "flagged_keywords": []
    }
  ],
  "details": {}
}
```

### E1 unsigned email claims authentication pass

```json
{
  "scan_type": "email",
  "threat_level": "no_warning",
  "summary": "No immediate red flags in email header analysis.",
  "indicators": [
    {
      "label": "SPF: Pass",
      "detail": "Sender Policy Framework (SPF) check passed — the sending server is authorized.",
      "severity": "no_warning",
      "flagged_keywords": []
    },
    {
      "label": "DKIM: Pass",
      "detail": "DomainKeys Identified Mail (DKIM) signature verified — email content is authentic.",
      "severity": "no_warning",
      "flagged_keywords": []
    },
    {
      "label": "DMARC: Pass",
      "detail": "DMARC alignment passed — the email aligns with the domain's policy.",
      "severity": "no_warning",
      "flagged_keywords": []
    }
  ],
  "details": {}
}
```

### E2 uploaded authentication failure

```json
{
  "scan_type": "email",
  "threat_level": "potential_threat",
  "summary": "This email shows strong indicators of spoofing or phishing.",
  "indicators": [
    {
      "label": "SPF: Fail",
      "detail": "SPF check FAILED — the sending server is not authorized to send on behalf of this domain. This is a strong spoofing indicator.",
      "severity": "potential_threat",
      "flagged_keywords": []
    },
    {
      "label": "DKIM: Fail",
      "detail": "DKIM signature verification FAILED — the email may have been tampered with.",
      "severity": "potential_threat",
      "flagged_keywords": []
    },
    {
      "label": "DMARC: Fail",
      "detail": "DMARC check FAILED — the email does not align with the domain's authentication policy.",
      "severity": "potential_threat",
      "flagged_keywords": []
    }
  ],
  "details": {}
}
```

### E3 legitimate-style outsourced reply handling

```json
{
  "scan_type": "email",
  "threat_level": "potential_threat",
  "summary": "This email shows strong indicators of spoofing or phishing.",
  "indicators": [
    {
      "label": "Reply-To Domain Mismatch",
      "detail": "The 'From' address domain (clinic.example.org) differs from the 'Reply-To' domain (service.example.net). This is a strong indicator of email spoofing — replies would go to a different domain.",
      "severity": "potential_threat",
      "flagged_keywords": []
    },
    {
      "label": "SPF: Not Found",
      "detail": "No SPF authentication header found. The sender's authorization cannot be verified.",
      "severity": "use_caution",
      "flagged_keywords": []
    },
    {
      "label": "DKIM: Not Found",
      "detail": "No DKIM signature found. Email authenticity cannot be cryptographically verified.",
      "severity": "use_caution",
      "flagged_keywords": []
    },
    {
      "label": "DMARC: Not Found",
      "detail": "No DMARC policy header found. The domain may not enforce email authentication.",
      "severity": "use_caution",
      "flagged_keywords": []
    }
  ],
  "details": {}
}
```

### B1 valid address without consent

```json
{
  "scan_type": "breach",
  "threat_level": "use_caution",
  "summary": "Email format is valid. Consent is required to check HaveIBeenPwned database.",
  "indicators": [
    {
      "label": "Consent Required",
      "detail": "To check this email against known data breach databases, you must provide consent. No data was sent externally.",
      "severity": "use_caution",
      "flagged_keywords": []
    }
  ],
  "details": {
    "validated": true,
    "checked_externally": false
  }
}
```

### B2 valid address + consent, provider disabled

```json
{
  "scan_type": "breach",
  "threat_level": "use_caution",
  "summary": "The breach check returned inconclusive results.",
  "indicators": [
    {
      "label": "HIBP: Not Configured",
      "detail": "HaveIBeenPwned API key is not set. Configure HIBP_API_KEY in engine/.env",
      "severity": "use_caution",
      "flagged_keywords": []
    }
  ],
  "details": {
    "validated": true,
    "checked_externally": true
  }
}
```

### B3 mistyped address

```json
{
  "scan_type": "breach",
  "threat_level": "use_caution",
  "summary": "Invalid email address format.",
  "indicators": [
    {
      "label": "Invalid Email",
      "detail": "'tester.example.net' is not a valid email address format.",
      "severity": "use_caution",
      "flagged_keywords": []
    }
  ],
  "details": {}
}
```

## Reproduction / إعادة التشغيل

Use the existing engine venv interpreter. From engine/, pipe the following block to .\venv\Scripts\python.exe -B - using a PowerShell single-quoted here-string, or execute it in an ephemeral Python session. It generates all exact inputs in memory, writes no fixture files, disables provider credentials and blocks outbound connections. Only selected response fields are printed. JSON uses ASCII escapes for Windows console compatibility.

```python
import asyncio, io, json, sys, time
import config
settings = config.Settings(_env_file=None)
config.get_settings = lambda: settings
config.provider_overrides.set({name: "" for name in ("virustotal_api_key","safe_browsing_api_key","gemini_api_key","hibp_api_key")})
import main, cv2
from PIL import Image
from fastapi import UploadFile
from core.provenance import rules_digest

loop = asyncio.new_event_loop()
blocked = []
def guard(event, args):
    if event in ("socket.connect", "socket.getaddrinfo", "subprocess.Popen"):
        blocked.append(event)
        raise PermissionError("Audit harness blocked outbound network or subprocess")
sys.addaudithook(guard)

def upload(data, name):
    return UploadFile(file=io.BytesIO(data), filename=name)

def qr(payload):
    image = cv2.QRCodeEncoder_create().encode(payload)
    image = cv2.copyMakeBorder(image, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255)
    image = cv2.resize(image, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    return cv2.imencode(".png", image)[1].tobytes()

def eml(sender, reply, auth):
    return (f"From: {sender}\r\nTo: reader@example.test\r\nReply-To: {reply}\r\nSubject: Appointment confirmation\r\n{auth}\r\n\r\nA synthetic appointment reminder.").encode()

png=io.BytesIO()
Image.new("RGB", (16,16), "white").save(png, format="PNG")
cases = [
 ("link","L1 bare domain",{"url":"example.com","user_consent":False}),
 ("link","L2 HTTP address",{"url":"http://library.example.org/calendar","user_consent":False}),
 ("link","L3 authority disguise + consent, providers disabled",{"url":"https://paypal.com@billing.example.net/verify","user_consent":True}),
 ("file","F1 ordinary text",("notes.txt",b"Meeting at 10:00 tomorrow.\n",False)),
 ("file","F2 real PNG with misleading PDF extension",("receipt.pdf",png.getvalue(),False)),
 ("file","F3 truncated PDF prefix + consent, provider disabled",("invoice.pdf",b"%PDF-1.7\nThis is inert synthetic data, not a valid PDF.\n",True)),
 ("sms","S1 English OTP safety advice",{"message":"Your verification code is 123456. Do not share this code with anyone.","user_consent":False}),
 ("sms","S2 Arabic request to share secret",{"message":"أرسل رمز التحقق فوراً لتجنب إيقاف حسابك","user_consent":False}),
 ("sms","S3 ordinary reminder + consent, provider disabled",{"message":"Your appointment is confirmed for tomorrow at 10 AM.","user_consent":True}),
 ("qr","Q1 URL QR",("https://library.example.org/hours",False)),
 ("qr","Q2 Wi-Fi QR",("WIFI:T:WPA;S:AuditGuest;P:synthetic-test-password;;",False)),
 ("qr","Q3 bare www QR + consent, providers disabled",("www.billing.example.net/verify",True)),
 ("domain","D1 domain",{"domain":"example.com"}),
 ("domain","D2 HTTPS www/path",{"domain":"https://www.example.org/about"}),
 ("domain","D3 subdomain",{"domain":"library.example.net"}),
 ("email","E1 unsigned email claims authentication pass",("Clinic <appointments@clinic.example.org>","appointments@clinic.example.org","Authentication-Results: untrusted.example; spf=pass; dkim=pass; dmarc=pass")),
 ("email","E2 uploaded authentication failure",("Clinic <appointments@clinic.example.org>","appointments@clinic.example.org","Authentication-Results: mx.example; spf=fail; dkim=fail; dmarc=fail")),
 ("email","E3 legitimate-style outsourced reply handling",("Clinic <appointments@clinic.example.org>","help@service.example.net","")),
 ("breach","B1 valid address without consent",{"email":"tester@example.com","user_consent":False}),
 ("breach","B2 valid address + consent, provider disabled",{"email":"tester@example.org","user_consent":True}),
 ("breach","B3 mistyped address",{"email":"tester.example.net","user_consent":False}),
]
async def execute():
    records=[]
    for scanner,label,value in cases:
        start=time.perf_counter()
        before=len(blocked)
        try:
            if scanner=="link": result=await main.scan_link_endpoint(main.LinkRequest(**value))
            elif scanner=="file": result=await main.scan_file_endpoint(upload(value[1],value[0]),value[2])
            elif scanner=="sms": result=await main.scan_sms_endpoint(main.SMSRequest(**value))
            elif scanner=="qr": result=await main.scan_qr_endpoint(upload(qr(value[0]),"audit-qr.png"),value[1])
            elif scanner=="domain": result=await main.scan_domain_endpoint(main.DomainRequest(**value))
            elif scanner=="email": result=await main.scan_email_endpoint(upload(eml(*value),"audit.eml"))
            else: result=await main.scan_breach_endpoint(main.BreachRequest(**value))
            safe={k:result[k] for k in ("scan_type","threat_level","summary","indicators")}
            safe["details"]={k:v for k,v in result.get("details",{}).items() if k in ("host","scheme","scheme_inferred","input_valid","connection_check","detected_mime","detected_kind","file_size_bytes","sha256","flagged_keywords","message_length","qr_type","password_present","checked_externally","validated","user_consent","external_apis_used")}
            records.append({"case":label,"ms":round((time.perf_counter()-start)*1000,2),"blocked_operations":blocked[before:],"output":safe})
        except Exception as error:
            records.append({"case":label,"exception_type":type(error).__name__,"blocked_operations":blocked[before:]})
    print(json.dumps({"rules_sha256":rules_digest(),"cases":records},ensure_ascii=True,indent=2))
try:
    loop.run_until_complete(execute())
finally:
    loop.close()

```

## Tests and verification / الاختبارات والتحقّق

- From engine/: .\venv\Scripts\python.exe -B -m unittest discover -s tests — 65 tests passed in 5.394 seconds.
- From laravel/: php vendor/bin/phpunit --exclude-group live-engine — 69 tests, 500 assertions passed in 9.908 seconds. Uses the existing in-memory SQLite test configuration.
- Live Laravel/ASGI integration tests were excluded. Existing unit doubles do not demonstrate real vendor availability.
- All 21 recorded invocations returned results without uncaught exceptions. Only the three WHOIS cases attempted outbound sockets; all three were blocked.
- No production scanner or controller was patched to obtain these results. Only this report is an intended source change; existing test runners may update disposable caches/logs.
- SHA-256 comparison around report generation matched all 22 tracked audit source/rule files, including core/external modules, engine orchestration/configuration, ScanController, EngineClient and AGENTS.md.
- Successful live WHOIS records, vendor responses, browser consent UX, actual OAuth and real database contents were not tested.

## Prioritized fix list / أولويات الإصلاح

1. **P0 — Correct email authentication claims / تصحيح ادعاءات المصادقة.** Label uploaded SPF/DKIM/DMARC as untrusted reported assertions until independent verification or a trusted receiver boundary exists. Make parse failures incomplete rather than red. Add E1-style forged/duplicate/conflicting header tests. Evidence: engine/core/email_scanner.py:31,95,100,132,160.
2. **P0 — Enforce metadata-only storage / منع حفظ المحتوى الخام.** Remove raw email headers/addresses, QR destinations and message excerpts from persisted history/cases under AGENTS.md. Review snapshot/redaction together, including secrets inside values. Evidence: ScanController.php:90; laravel/app/Services/CaseReports.php:12; laravel/app/Services/TechnicalResponse.php:10; laravel/app/Http/Controllers/CaseController.php:43.
3. **P1 — Separate availability from risk / فصل التوفر عن الخطورة.** Add unavailable/inconclusive/completeness fields; correct attempted versus completed provider metadata and breach privacy text. A missing provider must not imply a suspicious message. Repros: L3, S3, B2. Evidence: engine/core/models.py:29; engine/main.py:251,317,429.
4. **P1 — Validate provider success schemas / تدقيق استجابات المزوّدين.** Missing VT stats or invalid HIBP shapes must be incomplete. Preserve pending/not-seen states; replace confirmed-threat guarantees with actual provider evidence. Test malformed successes, pending, 401/403/404/429 and timeouts. Evidence: engine/external/apis.py:115,164,173,183,366.
5. **P1 — Unify QR URL handling / توحيد معالجة روابط QR.** Carry normalized URL/input_valid, honor consent for supported www destinations, explicitly handle unsupported schemes/barcode formats, and refresh summaries after merged results. Repro Q3. Evidence: engine/core/qr_payload.py:35; engine/core/qr_scanner.py:11; engine/main.py:345.
6. **P1 — Align timeout budgets and sanitize errors / ضبط المهل وتنقية الأخطاء.** Bound entire provider and WHOIS jobs, account for VT's sequential calls, and address work surviving Laravel timeout. Evidence: engine/core/domain_scanner.py:45; engine/external/apis.py:85,104; ScanController.php:135.
7. **P2 — Calibrate heuristic wording and coverage / توثيق حدود القواعد.** Avoid treating IPs, young/private registration or Reply-To differences as proof. Expose file-signature limits, unsupported formats, message/URL/model truncation coverage. Evaluate benign/adversarial labeled data separately from unit tests. Evidence: engine/core/link_scanner.py:90; engine/core/domain_scanner.py:81,143; engine/core/email_scanner.py:68; engine/core/file_signatures.py:15.
8. **P2 — Normalize domains and dates / تحسين معالجة النطاقات والتواريخ.** Validate hosts/IDNA/userinfo, handle missing/unexpected/future dates, and explicitly decide registry-consent policy. Evidence: engine/core/domain_scanner.py:22,55,71.
9. **P2 — Bilingual evidence and reusable services / أدلة ثنائية اللغة ومنطق مشترك.** Provide Arabic/English explanations and structured sources; move breach orchestration into core and Laravel orchestration into services, and repair silently dropped metadata names. Evidence: engine/core/models.py:22; engine/main.py:389; ScanController.php:126,224. Add research/limits design notes before implementing future features as required by AGENTS.md.

## Completion record / سجل الإنجاز

Summary: seven scan paths inspected, 21 safe synthetic runs recorded, and 134 existing tests passed.

Changed files: docs/AUDIT.md.

How to test: use the reproduction harness and commands above.

Known limitations: no live third-party or successful live WHOIS verification, no browser-to-Laravel-to-engine end-to-end run, and no accuracy certification. Source-derived risks are distinguished from observed runtime repros. Recommendations above are proposed fixes, not applied changes.

