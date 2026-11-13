# Legal and information pages — 2026-11-13

TODO-LEGAL-REVIEW: supervisor / qualified Jordanian counsel must review all legal copy and deployment details before public release. This implementation is not a compliance certification.

## Research and scope

Primary sources checked on 2026-11-13:
- [Official bilingual Personal Data Protection Law 24/2023](https://www.modee.gov.jo/EBV4.0/Root_Storage/EN/1/PDP_Law_-_English_Version-_officail_translation.pdf): articles 4–5 (rights and specific recorded consent), 14–15 (transfers). Consent alone is not a blanket determination that a transfer is lawful.
- [Ministry privacy policy guide](https://modee.gov.jo/ebv4.0/root_storage/ar/eb_list_page/%D8%A7%D9%84%D8%AF%D9%84%D9%8A%D9%84_%D8%A7%D9%84%D8%A5%D8%B1%D8%B4%D8%A7%D8%AF%D9%8A_%D9%84%D8%A5%D8%B9%D8%AF%D8%A7%D8%AF_%D8%B3%D9%8A%D8%A7%D8%B3%D8%A9_%D8%A7%D9%84%D8%AE%D8%B5%D9%88%D8%B5%D9%8A%D8%A9.pdf): clear notices reflecting actual collection, purposes, retention, security and complaints.
- [Ministry FAQ](https://modee.gov.jo/EN/Pages/FAQs) and [current implementing instruments](https://www.modee.gov.jo/AR/List/%D8%A7%D9%84%D9%82%D9%88%D8%A7%D9%86%D9%8A%D9%86_%D9%88%D8%A7%D9%84%D8%A3%D9%86%D8%B8%D9%85%D8%A9_%D9%88_%D8%A7%D9%84%D8%AA%D8%B9%D9%84%D9%8A%D9%85%D8%A7%D8%AA_%D8%A7%D9%84%D8%B5%D8%A7%D8%AF%D8%B1%D8%A9_%D8%A8%D9%85%D9%82%D8%AA%D8%B6%D8%A7%D9%87). Objection has legal limits; current instruments require professional review.

The 14-calendar-day response target is an AmanLink operational target, **not an asserted statutory deadline**. Any shorter binding deadline takes precedence. Deadlines use Asia/Amman, never fixed offsets.

## Actual implementation and limits

Eight public Blade pages default to Arabic, with explicit English links and RTL/LTR. Shared footer also covers the standalone error template. Legal translation sources and templates carry TODO-LEGAL-REVIEW. No frontend dependency or engine change.

Controller identity, public contact email and team details are deliberately unconfigured: the owner deferred providing them. The UI discloses this and the draft status; no invented contact or institutional endorsement. Edit config/legal.php after confirmation, without changing .env or keys.

First-login notice records a specific policy/terms version and timestamp only after an unchecked checkbox is submitted. OAuth itself still obtains Google profile information before this notice; a pre-sign-in disclosure links to the policy. This acknowledgment does not opt users into providers, Family Circle, or saved cases, and is not a substitute for their separate consent. It is a non-blocking notice, not a new authorization gate for existing scanners. Until the identity and legal review are complete it must not be presented as proof of valid deployment-wide consent.

Contact and rights forms accept categories only: no free text, uploaded evidence, scan inputs or new email addresses. Rights requests require an authenticated account; guests may leave categorical contact feedback without a reply channel. Account holders see their own request status; authorized admins have a private queue. A status update is not automatic fulfillment of export/correction/deletion requests. Withdrawal of the account acknowledgment is immediate and signs out; provider switches remain per-check. No outbound email is sent. User identity verification for substantive rights fulfillment is manual. Requests cascade on account purge; closed requests are eligible for pruning after 90 days. Open requests remain until handled. No request bodies are flashed to sessions.

Existing account purge eligibility starts after the 14-day restore window, and depends on the configured scheduler. This task does not execute account purges. New request cleanup deletes only closed categorical tickets; it never purges accounts. Case encryption is application encryption, not end-to-end. Existing community reports can contain optional descriptions and targets; these are separate from transient scanner input, so the policy must not promise that all features store metadata only. Hosting/access logs and backup retention require operator review; do not claim unverified backup erasure. Family Circle uses mutual acceptance and in-app metadata alerts, not automatic email.

Official fraud channels are read from the verified, fresh directory through FraudAdvice; missing police channels remain unavailable. No invented numbers or live external calls from these pages. Methodology explains the actual rule system without inventing shared weights across scanners.

## Verification

PHPUnit covers all eight routes in Arabic/English, footer links (including offline HTML), draft disclosure, category-only requests and rejected input non-persistence, ownership/admin access, consent/version validation, withdrawal, retention boundary, and directory-only reporting. Node tests exercise service-worker cache exclusions and POST non-interception. The public shell cache version was advanced for the offline footer and legal stylesheet; legal/request HTML is not cached. Database timestamps stay UTC after calculation in Asia/Amman; displayed dates use Asia/Amman.

Commands:
- `cd laravel; php vendor/bin/phpunit --exclude-group live-engine --no-progress`
- `cd laravel; php vendor/bin/phpunit --filter LegalPagesTest --no-progress`
- `node --test (Get-ChildItem laravel/tests/browser -Filter '*.test.mjs' | ForEach-Object FullName)` (PowerShell, repo root)
- `cd engine; .\venv\Scripts\python.exe -m unittest discover -s tests`
- `docker compose up -d --wait postgres` then `docker compose run --rm phpunit php vendor/bin/phpunit --configuration phpunit.pgsql.xml --exclude-group live-engine --no-progress` (disposable DB only).

No JavaScript/CSS build or dependency installation is required by this change. Blade rendering and direct HTTP checks verify actual generated HTML; this task does not claim a visual screenshot audit or full WCAG certification. See WORK_LOG.md for final measured results.
