# AmanLink Phase 2 — implementation and demonstration

## Family Circle

Open `/family` with a verified Google account. The person being protected enters the guardian's Google email and consents to sharing alerts. The guardian signs in, opens the same page, and explicitly accepts. Invitations can be made before the guardian registers, expire after seven days, and are capped at ten live invitations/connections per member. Either party can revoke the connection. A one-way link protects the inviter; protecting each other requires two accepted invitations.

Future `potential_threat` scans create Laravel database notifications for accepted guardians. All scan types, including Message Lab, use the same creation hook. Alerts contain member name, scan type, timestamp, and response guidance; no raw messages, uploads, target URLs, or scan summaries. Alerts are durable and checked in the navigation every 15 seconds while the site is visible. `/family` lists alerts and marks them read. Email and push delivery are not configured. No invitations or alerts are emailed.

Manual demonstration: use two Google accounts, invite and accept, then scan synthetic text `Send OTP now` without external consent. The guardian sees a red-result notification. Repeat after revoking to verify there are no new alerts. Never use real passwords or OTP codes in demonstrations.

## Technical response and response guidance

Every fresh scan result includes a native keyboard-accessible Developer / Technical View disclosure. It shows the actual structured engine response with secret/token/password/prompt fields redacted. It does not claim to include full VirusTotal or Gemini upstream payloads. Blade escapes the JSON. Authenticated pages are private/no-store. Original input and full JSON are not added to saved history.

Red results show a type-specific incident guide for links/QR/domains, files, messages/email, or breaches. Saved scan pages also show the guide. A red scan is a warning, not proof that a device/account is compromised.

## SMS explanations

SMS and Message Lab now share contextual Arabic/English rules. Highlighted quotes support findings without marking ordinary OTP notices or advice not to share a code as a red result on their own. With explicit external consent, Gemini is asked for `flagged_keywords`. Returned strings must actually occur in the submitted text, are length/count bounded, and are escaped when highlighted. Malformed classification data yields a caution result, not a clean result. AI wording and confidence are not calibrated accuracy measurements. No real external Gemini request is made by the automated tests.

## Admin intelligence

`/admin` shows locally bundled Chart.js 4.5.1 charts: red/yellow/green distribution and daily scan volume, with accessible count tables. Top five red-result hostnames are ranked separately; this is not an independently verified malicious-domain feed. Data covers the last 30 Amman calendar days, includes repeated saved scans, excludes failed requests and future timestamps, and refreshes every 30 seconds while the page is visible. `/admin/intelligence` has the same verified administrator restriction as the dashboard. Original messages, files, and email addresses are excluded. Chart.js license is bundled beside the script.

## Verification commands

From `laravel`:

```powershell
php artisan migrate --force
php vendor/phpunit/phpunit/phpunit --exclude-group live-engine
$env:AMANLINK_LIVE_ENGINE='1'
php vendor/phpunit/phpunit/phpunit --group live-engine
```

From `engine`:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -q
```

PHP tests enforce an in-memory SQLite database before running migrations. Engine tests use synthetic inputs and mocked external services; OCR tests use the installed Windows OCR engine. Live-engine PHP tests require the engine at loopback port 8000. Restart the engine after changing Python code. The active setup is local at `http://localhost:8080`, with the Google callback at `/auth/google/callback` and no public tunnel.

Detailed optional cases, comparison, and the offline Evaluation Lab have since been implemented. See [REPORTS_AND_EVALUATION.md](REPORTS_AND_EVALUATION.md). Detailed evidence is retained only when the user explicitly saves a case; ordinary scan history still contains brief metadata.
