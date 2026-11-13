# Domain registration lookup / استعلام بيانات تسجيل النطاق

## Basis / الأساس

Use IANA's DNS RDAP bootstrap to select the authoritative registry, following
RFC 9224. Parse domain objects, events and registrar entities under RFC 9083,
with redaction metadata under RFC 9537. ICANN identifies RDAP as the definitive
gTLD registration source from 28 January 2025.

- https://data.iana.org/rdap/dns.json
- https://www.rfc-editor.org/rfc/rfc9224.html
- https://www.rfc-editor.org/rfc/rfc9083.html
- https://www.rfc-editor.org/rfc/rfc9537.html
- https://www.icann.org/en/announcements/details/icann-update-launching-rdap-sunsetting-whois-27-01-2025-en

Verified on 2026-11-12: .jo is absent from the IANA RDAP DNS bootstrap.
Its IANA delegation page classifies it as country-code, lists no RDAP base URL,
and lists whois.nic.net.jo. This is a discovery observation, not a permanent
exception in code. Recheck bootstrap and delegation data when their cache expires.

- https://www.iana.org/domains/root/db/jo.html

تم التحقق من أن .jo غير مدرج في ملف RDAP لدى IANA وقت إعداد هذا التغيير.
تُراجَع بيانات IANA وقت التشغيل، ولا يُفترض استمرار غياب الخدمة.

## Behavior / السلوك

Keep the synchronous core entry point used by the worker-thread FastAPI route.
Normalize IDNA domains using the bundled Public Suffix List. Reject userinfo,
IP addresses and invalid hosts. Query the registrable domain and retain the
submitted normalized host as metadata.

Cache bootstrap/delegation metadata for 24 hours and normalized registration
metadata for one hour, in bounded process-local memory. Never cache raw registry
contacts, emails, WHOIS text or full RDAP responses. Cache successful lookups only.
Honor Retry-After for 429/503 through a separate bounded origin cooldown.
Use five-second operation timeouts, at most three HTTP redirects and TLS
verification. Refuse non-HTTPS registry HTTP endpoints and unsafe destinations.

WHOIS fallback requires both no matching RDAP service in a successfully retrieved
bootstrap and a current IANA country-code classification with a WHOIS server.
Never fall back after RDAP errors/rate limits or for gTLDs. Query only that WHOIS
server, without following arbitrary WHOIS referrals.

Return lookup_status=inconclusive on failures, separately from the existing
three-value threat_level enum. A domain registration lookup alone supplies no
maliciousness verdict: its successful threat_level is no_warning, meaning no
security conclusion from this check, not a safety guarantee. Registration age
and expiry are weak/informational signals; privacy/redaction is neutral.
Every new signal carries a source and Arabic/English explanation.

تعرض النتيجة حالة الاستعلام مستقلة عن مستوى الخطورة. العمر والخصوصية
لا يثبتان الاحتيال أو الأمان. لا يُعد إخفاء البيانات دليلًا على الضرر.
تُعرض حدود التحقق ومصادر البيانات بالعربية والإنجليزية.

## Limits and verification / الحدود والتحقق

Registry dates may be missing, ambiguous or redacted, and expiration is not a
guaranteed deletion date. Missing registration dates make age unavailable.
HTTP timeout is per network phase, WHOIS timeout applies to each socket operation;
redirect count and response-size limits bound additional work. Process caches
are not shared across workers and reset on restart.
Record sanitized public registry fixtures with retrieval provenance. Unit tests
use those fixtures plus explicitly identified mutations for boundary/error cases.
An environment-gated live test checks actual IANA/registry access without keys.
Live lookup submits the test domain to those public services.

The domain form explains this submission before its explicit lookup action;
submitting it requests the public registration check. It does not authorize
VirusTotal, Safe Browsing, Gemini or HIBP. No API keys are required or changed.
WHOIS has no uniform response schema; unsupported ccTLD formats remain inconclusive.
The bundled Public Suffix List may lag newly delegated suffixes. Registry replies
and privacy markers cannot establish the identity or intent of an operator.

## Validation record / نتائج التحقق

Verified 2026-11-12:

- `engine/`: `venv/Scripts/python.exe -B -m unittest discover -s tests`:
  79 tests, OK; one opt-in live test skipped.
- `AMANLINK_LIVE_RDAP=1` with `unittest discover -s tests -p test_domain_scanner.py -k LiveDomainTest`:
  one live IANA/example.com RDAP test, OK. Restricted network execution initially
  returned an explicit inconclusive/network_error; permitted network execution passed.
- `laravel/`: `php vendor/bin/phpunit --exclude-group live-engine`:
  75 tests / 572 assertions, OK, isolated in-memory SQLite.
- `.jo` bootstrap absence and its IANA country-code/WHOIS delegation were verified;
  an actual successful `.jo` port-43 response is not asserted by the live test.
- No browser visual review or optional full local-service integration suite was run.

نجحت اختبارات المحرك والواجهة واختبار RDAP الحي المنفصل. لا يشمل ذلك
ضمان توفر WHOIS لنطاقات الأردن أو مراجعة بصرية شاملة للمتصفح.
