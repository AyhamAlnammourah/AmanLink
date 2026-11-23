# AmanLink — Threat Intelligence Platform

**Current website:** Flask and React, with the Python FastAPI scanner. See the [Flask setup guide](flask_web/README.md) to install and run the application on Windows with `start.ps1`. The Laravel instructions and earlier implementation notes below document the archived website.

A web-based threat intelligence platform that detects phishing and social engineering indicators in Links, SMS messages, Files, QR codes, Emails, and checks for Data Breaches.

**Master blueprint status:** see [MASTER_IMPLEMENTATION.md](MASTER_IMPLEMENTATION.md) for the full implemented checklist, operating limits, and verification. Open `/safety` for image privacy, phone reports, voice input, caregiver setup, learning exercises, and account settings. The current installation is local; automatic cleanup of explicitly deleted accounts after a 14-day restoration window was enabled with the user's separate approval.

**Phase 2 implemented:** consent-based Family Circle with private database alerts, redacted engine JSON disclosures, contextual Arabic/English SMS highlights with optional validated Gemini quotes, type-specific incident guides, and admin charts from saved scan data. See [PHASE_TWO.md](PHASE_TWO.md) for setup, limits, test commands, and a two-account demonstration.

**Evidence cases and Evaluation Lab:** fresh results can optionally be saved as encrypted private cases, downloaded as JSON, printed through the browser, and compared by verdict, rules fingerprint, indicator changes, and provider coverage. `/admin/evaluation` runs offline text-only / URL-only / combined comparisons on labeled UTF-8 CSV data. Reports separate synthetic and uploader-labeled real samples; no real-world accuracy claim is inferred from the bundled demonstration. See [REPORTS_AND_EVALUATION.md](REPORTS_AND_EVALUATION.md).

**Privacy-first:** Local analysis runs by default. External intelligence APIs are only used with explicit user consent.

For the proposed graduation-project scope, deliverables, and evaluation plan for a five-person team with under one month remaining, see [CAPSTONE_PLAN.md](CAPSTONE_PLAN.md). Proposed features are identified separately from the implemented platform.

**Link interpretation:** Bare domains such as `google.com` are analyzed with an inferred HTTPS scheme, without generating an HTTP warning. Local analysis does not connect to the destination or verify HTTPS/redirects. Explicit HTTP addresses produce a connection caution; HTTPS alone never establishes legitimacy. Domain boundaries use an offline Public Suffix List, and ordinary percent encoding in paths/queries is not treated as suspicious by itself.

## Message Lab and Administration

- **Message Lab:** Open `/message` after signing in. Paste a message from WhatsApp, SMS, Messenger, or another source, or upload a PNG/JPEG/WebP screenshot (5 MB maximum). Text extraction runs locally using Windows OCR with installed Arabic/English recognizers. Review and correct the extracted text before analysis. Screenshots are temporarily decoded with metadata removed, then deleted; original messages and screenshots are not saved in scan history.
- **Evidence report:** Arabic/English rules and visible-URL analysis produce highlighted quotes and a sequence of observed identity, pressure, requested action, and destination signals. Payment requests can be combined with destination warnings. This is an explainable rule-based baseline, not a trained or accuracy-calibrated classifier. It cannot establish sender identity, image authenticity, or hidden clickable link targets. At most five unique visible links are analyzed, and coverage is reported.
- **Administrator:** Set `ADMIN_EMAIL` in `laravel/.env`. Only that email, authenticated through Google with a verified-email claim, can access `/admin`. Sign out and back in after the first setup so verification is recorded. The configured admin is redirected to the dashboard after Google sign-in. Development login never grants admin access.
- **Account controls:** Each account begins with 100 scan credits and a 50-scan daily limit. Admins can adjust both or suspend an account. A successful scan costs one credit; failed requests and validation failures are refunded. Screenshot text extraction is separately rate-limited to 10 requests per minute and does not spend a scan credit. Daily limits reset at midnight in Asia/Amman.
- **Provider credentials:** Admins can replace or disable VirusTotal, Safe Browsing, Gemini, and HIBP keys from the dashboard. Overrides are encrypted in SQLite using Laravel's application key, never rendered or logged, and applied on the next request without restarting Python. A blank replacement field preserves the previous value or the existing engine environment fallback. Disabling a provider suppresses that fallback. These application scan credits are separate from a provider's billable model tokens.
- **Internal bridge:** Scan, OCR, and internal-status endpoints require `X-Engine-Secret`. Laravel sends per-request credential overrides over the configured private bridge; Python scopes them to the current request. Bind the engine to loopback, as the launcher does, and keep `ENGINE_API_SECRET` consistent in both environment files. Direct engine curl tests must include the shared-secret header. `/health` stays public and does not disclose credentials.

Local screenshot OCR currently requires Windows and the appropriate Windows OCR language packs. Other deployment targets require an OCR adapter; the app still accepts pasted text. Keep `APP_KEY` stable and backed up: regenerating it invalidates existing encrypted provider keys. OAuth client credentials and the engine bridge secret remain server configuration, outside the provider-key editor.

For additional proposed features and ways to evaluate them, see [FEATURE_ROADMAP.md](FEATURE_ROADMAP.md).

## Personal Profiles and Cross-Modal Checks

Open `/profile` after signing in. The profile shows the Google account photo (also used in the header), remaining credits, scans available now, the daily allowance and reset time, account creation date, verification/status, and seven-day activity. The photo and name sync at Google sign-in; no photo upload/edit endpoint is provided. If Google has no available photo, the interface falls back to the user's initial.

Scan history is integrated into the profile, with scan-type/result/date filters, pagination, private metadata detail pages, and a matching CSV export (latest 10,000 matching rows). Dates and daily boundaries use Asia/Amman. `/history` remains a compatible alias. All history queries and exports are scoped to the signed-in account; exports exclude raw details and normalize spreadsheet-formula prefixes. Old double-encoded metadata records remain readable.

Message Lab now decodes website URLs from readable QR codes in a screenshot and compares their registered domains with the reviewed text. It distinguishes same-domain, different-domain, QR-only, and incomplete-coverage cases. Different domains create a caution signal, not proof of fraud. QR extraction context is encrypted, bound to the account, and expires in 30 minutes. Only the comparison status/count metadata is saved in history, not the QR URL or screenshot. No QR destination is visited.

See [FEATURE_MATRIX.md](FEATURE_MATRIX.md) for the implemented feature inventory and limits.

## Architecture

Local anti-fraud help includes `/call` (a private-by-design categorical call-risk
questionnaire), six Arabic/English rule packs, directory-backed response advice
and on-device read-aloud. Reviewed TRC reporting contacts are available; PSD
contacts remain unverified because the official source was inaccessible.
See [local anti-fraud design, sources and tests](docs/LOCAL_ANTI_FRAUD_DESIGN.md).

The sourced corporate directory is at `/directory`; administrators curate and
approve references at `/admin/directory`. Five CSV starters in `data/entities/`
are **TODO-VERIFY drafts only**, never public or used as official matches. See
[directory provenance, seeding and monthly checks](docs/OFFICIAL_DIRECTORY_DESIGN.md).

Users can choose Normal (default) or Expert result views from Profile/Settings,
or skip the first-login question. Both use the same scan result. Expert evidence,
provider coverage, rules fingerprints and metadata JSON export are website-only;
future mobile clients should link to the website for these tools. New controls
support Arabic RTL and English LTR. See [experience level design and tests](docs/EXPERIENCE_LEVEL_DESIGN.md).

Laravel scan orchestration lives in `App\Services\Scan`, with one service per
scan type and immutable request-only DTOs. Controllers validate HTTP input and
render the existing views. SQLite connections use WAL and a 5-second busy
timeout. A disposable PostgreSQL test environment is available through
`docker compose run --rm phpunit` after `docker compose up -d --wait postgres`
and `docker compose build phpunit`.

See [the architecture design](docs/SCAN_ARCHITECTURE_DESIGN.md) and
[PostgreSQL testing and migration guide](docs/POSTGRESQL_MIGRATION.md).
The guide preserves the existing application encryption key and does not migrate
live data automatically.

```
┌─────────────────────────────────────────────────┐
│              User (Browser)                      │
│                  │                               │
│    ┌────────────▼────────────┐                   │
│    │  Laravel (PHP 8+)       │                   │
│    │  - Blade Views (UI)     │                   │
│    │  - Auth (OAuth)         │                   │
│    │  - SQLite (Eloquent)    │                   │
│    │  - Http::post() bridge  │                   │
│    └────────────┬───────────┘                   │
│                 │ REST API                       │
│    ┌────────────▼────────────┐                   │
│    │  Python FastAPI Engine  │                   │
│    │  - Local scanners       │                   │
│    │  - External APIs        │                   │
│    │  (consent-gated)        │                   │
│    └─────────────────────────┘                   │
└─────────────────────────────────────────────────┘
```

## Project Structure

```
AmanLink-Buddy/
├── engine/                      # Python FastAPI Scanning Engine
│   ├── main.py                  # FastAPI app entry point
│   ├── config.py                # Environment settings
│   ├── requirements.txt         # Python dependencies
│   ├── .env.example             # API keys template
│   ├── core/                    # Local scanning modules
│   │   ├── models.py            # Shared response models
│   │   ├── link_scanner.py      # URL analysis
│   │   ├── file_scanner.py      # SHA-256 hashing
│   │   ├── sms_scanner.py       # Social engineering patterns
│   │   ├── qr_scanner.py        # QR code extraction
│   │   ├── domain_scanner.py    # RDAP registration context; restricted ccTLD WHOIS fallback
│   │   └── email_scanner.py     # Email header analysis
│   └── external/                # External API integrations
│       └── apis.py              # VirusTotal, Safe Browsing, Gemini, HIBP
│
├── laravel/                     # Laravel PHP Application
│   ├── composer.json
│   ├── .env.example
│   ├── app/
│   │   ├── Http/Controllers/
│   │   │   ├── HomeController.php
│   │   │   ├── ScanController.php       # Bridge to FastAPI
│   │   │   └── Auth/SocialiteController.php
│   │   └── Models/
│   │       ├── User.php
│   │       └── ScanResult.php
│   ├── routes/
│   │   └── web.php
│   ├── config/
│   │   ├── app.php
│   │   ├── auth.php
│   │   ├── database.php
│   │   ├── services.php
│   │   └── session.php
│   ├── database/
│   │   └── migrations/
│   │       └── ...create_amanlink_tables.php
│   ├── resources/views/
│   │   ├── layouts/app.blade.php
│   │   ├── home.blade.php
│   │   └── scan/
│   │       ├── index.blade.php
│   │       ├── link.blade.php
│   │       ├── file.blade.php
│   │       ├── sms.blade.php
│   │       ├── qr.blade.php
│   │       ├── domain.blade.php
│   │       ├── email.blade.php
│   │       ├── breach.blade.php
│   │       ├── result.blade.php
│   │       └── history.blade.php
│   └── public/
│       ├── css/app.css
│       └── js/app.js
│
└── README.md                    # This file
```

## Quick Start

### Start both services on Windows (after initial setup)

From the project root, run:

```powershell
.\start.ps1
```

The launcher starts the Python engine on `127.0.0.1:8000` and Laravel on `127.0.0.1:8080`, checks that both are ready, and prints the website URL: **http://localhost:8080**. Existing healthy services are reused. Background service logs are written to `.run/`. Run the launcher again after restarting your computer or if a service stops.

**All scans showing “Scan Error”?** Check **http://127.0.0.1:8000/health**. Laravel being online does not mean Python is running. Start both services with the launcher. If a service cannot start, inspect `.run/engine-error.log` or `.run/web-error.log`. The initial dependency and database setup is described below.

### Step 1: Start the Python Engine

```bash
cd engine

# Create virtual environment
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy .env and add API keys (optional — local scanning works without keys)
cp .env.example .env

# Start the engine
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

The engine will be available at `http://127.0.0.1:8000`.  
Verify it's running: `curl http://127.0.0.1:8000/health`

### Step 2: Set Up Laravel

**Prerequisites:** PHP 8.2+ and Composer must be installed.

```bash
cd laravel

# Install dependencies
composer install

# Copy environment file
cp .env.example .env

# Replace ENGINE_API_SECRET in both laravel/.env and engine/.env with the same
# fresh random secret before scanning. The example placeholder intentionally fails closed.

# Generate application key
php artisan key:generate

# Create SQLite database directory and file
mkdir -p database
touch database/amanlink.sqlite

# Run migrations
php artisan migrate

# Start the development server (port 8080 — the engine uses 8000)
php artisan serve --host=127.0.0.1 --port=8080
```

> **Ports:** FastAPI engine → `8000`, Laravel app → `8080`.
> Open the web app at **http://localhost:8080**. The server may bind to `127.0.0.1`, but use the same browser hostname as the OAuth callback so session cookies survive sign-in.
> `APP_URL` and all OAuth redirect URIs in `.env` must use **8080**.
> The shared engine secret must be a fresh value configured identically in both `.env` files. Keep the files private; the `.env.example` files contain only placeholders.

### Step 3: Configure OAuth (Optional)

> **Important:** Create an **OAuth consent screen** first (APIs & Services → OAuth consent screen).
> Configure the app's audience and consent screen. For an external app in **Testing** mode, add the accounts you want to test under **Test users**.

1. **Google:** Go to [Google Cloud Console](https://console.cloud.google.com/apis/credentials)
   - Create credentials → **OAuth client ID** → Application type: **Web application**
   - Under **Authorized redirect URIs**, add **exactly**:
     ```
     http://localhost:8080/auth/google/callback
     ```
   - Copy Client ID and Secret to `laravel/.env`
   - Save, then run `php artisan config:clear`
2. **Facebook:** Go to [Facebook Developers](https://developers.facebook.com/apps/)
   - Create a new app
   - Set redirect URI to `http://localhost:8080/auth/facebook/callback`
   - Copy App ID and Secret to `laravel/.env`

### Troubleshooting OAuth

`Error 400: redirect_uri_mismatch` means the redirect URI sent by the app does not match an authorized redirect URI on the Google OAuth client. This can come from either the app configuration or the Cloud Console configuration. Google requires an exact match, including scheme, hostname, port, path, and trailing slash ([Google documentation](https://developers.google.com/identity/protocols/oauth2/web-server#authorization-errors-redirect-uri-mismatch)).

Run this safe diagnostic first; it prints credential presence, callback URLs, TLS configuration, and session storage status, never secret values:

```bash
cd laravel
php artisan oauth:check
```

**Verified during the November 8, 2026 review:** the callback was registered in Google Cloud, and the user confirmed that real Google sign-in and administrator access work after the provider connection fixes.

The review also reproduced PHP `cURL error 60` when contacting Google: this Windows PHP installation has no configured CA bundle. Socialite now uses Windows' native trusted CA store when available and no explicit PHP cURL CA bundle is configured, with TLS certificate and hostname verification retained. No global PHP or Windows settings are changed. On other systems, configure a trusted CA bundle in PHP if needed; do not disable TLS verification.

**Fix, step by step — in Google Cloud Console:**

1. Open [APIs & Services → Credentials](https://console.cloud.google.com/apis/credentials).
2. Click the **OAuth 2.0 Client ID whose ID starts with the same value as `GOOGLE_CLIENT_ID` in `laravel/.env`**. Editing a different client has no effect.
3. Confirm **Application type = Web application**. If it says *Desktop app*, *Android*, or *iOS*, Google does not allow custom redirect URIs — delete it and create a **Web application** client instead.
4. Find the field **Authorized redirect URIs** (NOT "Authorized JavaScript origins") and click **+ ADD URI**.
5. Paste exactly (no trailing slash, no `127.0.0.1`, no `https`, no port 8000):
   ```
   http://localhost:8080/auth/google/callback
   ```
6. Click **SAVE**, allow the provider settings to update, then retry.
7. Also make sure an **OAuth consent screen** exists. While it is in **Testing** mode, add your own email to **Test users**, otherwise Google shows a separate "Access blocked" error.
8. Run `php artisan config:clear` and retry.

| Google error | Cause | Fix |
|---|---|---|
| `Error 400: redirect_uri_mismatch` | URI not registered, wrong field, wrong client, or Desktop-app type | Steps 2–6 above |
| `invalid_client` | Incorrect/deleted client or invalid client credentials during token exchange | Verify the client ID, secret, and application type |
| `invalid_request` | Missing or invalid OAuth request settings | Check the actual error description and consent screen configuration |
| `Access blocked: app has not completed verification` | Testing mode, your email not whitelisted | Add your email under **Test users** |
| Session expired / invalid state | Changed hostname, expired session, or blocked cookies | Restart sign-in from the homepage using the callback's hostname; allow cookies |
| PHP `cURL error 60` | PHP cannot verify the provider's certificate chain | Use the native Windows trust store (configured for Socialite) or configure a trusted CA bundle |

The application now redirects unauthenticated visitors to the homepage and remembers their destination. Local OAuth initiation on `127.0.0.1` redirects to the configured loopback callback origin **before** creating state. OAuth state validation remains enabled; do not use `stateless()` to mask session errors.

Google uses the current token endpoint (`oauth2.googleapis.com/token`) and OpenID profile endpoint (`openidconnect.googleapis.com/v1/userinfo`). A transient HTTP 500/502/503/504 or connection failure during a read of the profile/signing keys is retried once. Token-exchange POST requests are never automatically replayed because authorization codes are single-use. Certificate verification and OAuth state checks remain enabled.

If Google sign-in fails, the page now shows a **Reference**. Match it to the `OAuth sign-in failed` event in `laravel/storage/logs/laravel.log`. Events record only the phase (token exchange/profile/account setup), HTTP status, exception class, and recognized provider error category. Request/response bodies, authorization codes, tokens, client secrets, and profile data are never included in these diagnostic events. A provider HTTP 5xx failure occurs before local administrator role checks; changing the admin email cannot repair that network/provider failure. Start a fresh sign-in attempt after the provider becomes available.

To see the exact URL the app sends to Google:
```bash
curl -s -D - -o /dev/null http://127.0.0.1:8080/auth/google | grep -i location
```

### Local development login (no OAuth needed)

When `APP_ENV=local` and `APP_DEBUG=true`, a **Dev Login (local testing)** button appears on the homepage. It creates/signs in a local test user so all 7 scan types and history can be tested while OAuth is being configured. The route (`POST /auth/dev-login`) is not registered in production.

### Step 4: Configure External API Keys (Optional)

Add API keys to `engine/.env` for external intelligence:

| API                  | Key Name                | Where to Get                                     |
| -------------------- | ----------------------- | ------------------------------------------------ |
| VirusTotal           | `VIRUSTOTAL_API_KEY`    | <https://www.virustotal.com/gui/my-apikey>       |
| Google Safe Browsing | `SAFE_BROWSING_API_KEY` | <https://developers.google.com/safe-browsing/v4> |
| Google Gemini        | `GEMINI_API_KEY`        | <https://aistudio.google.com/apikey>             |
| HaveIBeenPwned       | `HIBP_API_KEY`          | <https://haveibeenpwned.com/API/Key>             |

**Without API keys, all scans still work locally.** External APIs are only called when the user checks the consent box.

## Scan Types

| # | Scan Type   | Local Analysis                                                                | External (Consent Required) |
| - | ----------- | ----------------------------------------------------------------------------- | --------------------------- |
| 1 | **Link** | Offline weighted lexical rules, IDN/typo/brand comparisons, counts, ports and scheme hazards | Optional consented Safe Browsing, VirusTotal |
| 2 | **File**    | Streamed SHA-256/size, magic/MIME/extension checks, bounded ZIP/Office/PDF inspection | Consented VirusTotal GET by hash only; no report is inconclusive |
| 3 | **SMS**     | Urgency, OTP, financial keywords, URL detection, scam phrases                 | Gemini AI analysis          |
| 4 | **QR Code** | Bounded pyzbar + OpenCV multi-code decoding; rotation/contrast retries; typed URL, Wi-Fi, vCard, SMS, tel and payment inspection; offline link rules | Safe Browsing, VirusTotal (explicit consent, up to five web URLs) |
| 5 | **Domain**  | RDAP: dates, registrar, nameservers, status; ccTLD-only WHOIS fallback         | Explicit public lookup submission |
| 6 | **Email**   | Reported SPF/DKIM/DMARC, calculated alignment, header/name discrepancies, up to five local link checks | Optional consented DNS TXT |
| 7 | **Breach**  | Explicit-consent HIBP account exposure; names, dates and data classes; optional browser-only password range check | HIBP account API (paid key) / Pwned Passwords (free) |

## Threat Classification

| Level              | Color     | Meaning                                      |
| ------------------ | --------- | -------------------------------------------- |
| `potential_threat` | 🔴 Red    | Strong indicators of malicious activity      |
| `use_caution`      | 🟡 Yellow | Suspicious indicators requiring verification |
| `no_warning`       | 🟢 Green  | No immediate red flags detected              |

## Interface and Application Tests

The Blade interface uses local CSS, JavaScript, and SVG icons; no frontend build or remote font download is required. The toolkit supports search, keyboard navigation, visible focus, reduced motion, and responsive layouts. Scan forms retain text after validation errors, show upload limits, and reset their loading state after browser back navigation. External checks remain opt-in.

From `laravel/`, run:

```bash
php vendor/bin/phpunit
php artisan view:cache
php artisan oauth:check
```

PHPUnit uses an isolated in-memory SQLite database. It covers guest redirects, OAuth callback/state handling, account identity conflicts, sign-out, all scan pages, and TLS verification configuration. It does not log in to Google or change the Cloud project. These checks do not replace a visual browser review.

To test all seven scans through Laravel and the real local engine (synthetic inputs, isolated history database, optional external API checks disabled):

```powershell
# Start the services from the project root first, then:
cd laravel
$env:AMANLINK_LIVE_ENGINE = '1'
php vendor/bin/phpunit --group live-engine
Remove-Item Env:AMANLINK_LIVE_ENGINE
```

The live domain check queries IANA and the authoritative RDAP registry for `example.com`; an outage is reported as an inconclusive scan. The live suite skips by default. For isolated Python regression tests, including recorded RDAP fixtures, run from `engine/`:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

Opt in to the independent public RDAP smoke test (no local servers required):

```powershell
$env:AMANLINK_LIVE_RDAP = '1'
.\venv\Scripts\python.exe -B -m unittest discover -s tests -p test_domain_scanner.py -k LiveDomainTest
Remove-Item Env:AMANLINK_LIVE_RDAP
```

Discovery is cached for 24 hours and sanitized registration metadata for one hour
in process-local memory. Network operations use five-second timeouts; redirects
are bounded and registry rate limits are respected. Registration age and privacy
never establish a safety verdict. See [RDAP design and limits](docs/RDAP_DESIGN.md),
including the verified absence of .jo from IANA RDAP discovery at implementation time.

## Testing the Engine

```bash
# Health check
curl http://127.0.0.1:8000/health

# Link scan (local only)
curl -X POST http://127.0.0.1:8000/scan/link \
  -H "Content-Type: application/json" \
  -d '{"url": "http://suspicious-site.tk", "user_consent": false}'

# SMS scan (local only)
curl -X POST http://127.0.0.1:8000/scan/sms \
  -H "Content-Type: application/json" \
  -d '{"message": "URGENT: Verify your OTP at bit.ly/xyz", "user_consent": false}'

# Domain scan
curl -X POST http://127.0.0.1:8000/scan/domain \
  -H "Content-Type: application/json" \
  -d '{"domain": "google.com"}'
```

## Privacy & Data Handling

- **Consent First:** External APIs are never called without the user checking the consent box
- **File Privacy:** Only SHA-256 hashes are sent to VirusTotal — never the file itself
- **Minimal Storage:** SQLite stores only scan metadata (type, threat level, summary, timestamp). Raw files, messages, and emails are never persisted
- **Secrets in .env:** All API keys are stored in environment files, never hardcoded

## API Endpoints (FastAPI Engine)

| Method | Endpoint       | Body                               | Description        |
| ------ | -------------- | ---------------------------------- | ------------------ |
| GET    | `/health`      | —                                  | Health check       |
| POST   | `/scan/link`   | `{url, user_consent}`              | URL analysis       |
| POST   | `/scan/file`   | multipart: `file`, `user_consent`  | File hash analysis |
| POST   | `/scan/sms`    | `{message, user_consent}`          | Message analysis   |
| POST   | `/scan/qr`     | multipart: `image`, `user_consent` | QR extraction      |
| POST   | `/scan/domain` | `{domain}`                         | RDAP registration lookup |
| POST   | `/scan/email`  | multipart: `file` (.eml), optional `dns_consent` (default false) | Header/URL analysis; opt-in current DNS |
| POST   | `/scan/breach` | `{email, user_consent}`            | Direct HIBP account lookup; only count retained |

## Tech Stack

| Layer           | Technology                                                  |
| --------------- | ----------------------------------------------------------- |
| Frontend + Auth | Laravel 11 (PHP 8.2+), Blade Templates                      |
| Scanning Engine | Python 3.13, FastAPI, Pydantic                              |
| Database        | SQLite (via Eloquent ORM)                                   |
| Authentication  | Laravel Socialite (Google, Facebook OAuth)                  |
| External APIs   | VirusTotal, Google Safe Browsing, Gemini AI, HaveIBeenPwned |
| Local Libraries | pyzbar, OpenCV, python-whois, hashlib                       |

## Legal and informational pages

Public pages: `/privacy`, `/terms`, `/about`, `/contact`, `/faq`, `/report-fraud`, `/how-we-judge`, `/accessibility`. Arabic is first; `?lang=en` selects English. All legal copy is marked `TODO-LEGAL-REVIEW`. The owner deferred identity/contact/team details: configure confirmed public information in `laravel/config/legal.php` before public launch; do not treat the drafts as a compliance certification.

The first-login account acknowledgment records the current policy version and time, independently of optional scan-provider, Family Circle and case consent. It is a non-blocking notice; Google profile collection occurs before it and is disclosed before sign-in. Contact/rights forms accept categories only, with no attachments or outbound email. Rights requests require sign-in. Authorized administrators process them manually at `/admin/legal`; changing a ticket status does not execute a data-rights action. The proposed response target is 14 calendar days in Amman time, not a claim about a statutory deadline.

Migration: `cd laravel` then `php artisan migrate --force --path=database/migrations/2026_11_13_000003_create_legal_requests.php`. The scheduler prunes closed categorical requests after 90 days using `legal:prune`; this is separate from existing account deletion after the 14-day restore window. Do not run account-purge commands just to test these pages. See [design, official sources and limits](docs/LEGAL_INFORMATION_DESIGN.md) and [task memory](docs/WORK_LOG.md). Graphify is refreshed locally with `graphify update . --no-cluster` and queried before resuming work.

## User data rights

Use `/account/data` to download JSON/CSV after confirming the same verified Google identity through a fresh OAuth flow. Authorization lasts five minutes; Google may reuse its own session rather than request a password. Complete account exports stream all history and case metadata, profile, consent receipts and own privacy requests; raw inputs/summaries, case titles/snapshots, sessions and credentials are excluded. Legacy history and case download links also require verification. CSV values resist spreadsheet formulas. Provider permission receipts are recorded before dispatch; a failed receipt blocks the external check. No historical consent is invented. The existing 14-day restore window is retained, with bilingual confirmation UI. The privacy form/admin queue remains `/privacy#request-form` and `/admin/legal`. See [implementation, limits and test commands](docs/DATA_RIGHTS_DESIGN.md).

## Security operations

See [the security checklist, unresolved blockers, audit artifacts and test commands](docs/SECURITY.md). The engine must stay on loopback/private interfaces; use `--no-access-log --no-proxy-headers` with Uvicorn. Default/missing bridge credentials now fail closed on both sides. Actual secrets/.env were not changed: the owner must configure a strong matching bridge credential before scans can work. Laravel 11 currently has four unresolved advisories and needs a supported patched framework upgrade before public deployment. Session encryption can invalidate previous plaintext sessions once. Re-run both Composer and pip-audit checks for every deployment; a passing regression suite is not a clean dependency audit.

## Evaluation Lab v2 and feedback

At `/admin/evaluation`, upload UTF-8 CSV with the exact header `text,url,label,source,kind` (2–500 rows, 1 MiB). Labels are `potential_threat`, `use_caution`, `no_warning`; kinds are `synthetic` or `real`. The downloadable template contains 126 authored synthetic Arabic/English development cases, not real user messages. Local SMS/link/combined-message rules produce separate precision/recall/F1 tables per verdict, scanner, language and provenance. Missing checks are excluded and counted. This input format cannot evaluate files, QR images, email headers, RDAP or breach accounts; there is no real-world accuracy claim. Older v1 experiments remain available as legacy.

Fresh results offer optional metadata feedback. A second unchecked consent plus permission/provenance choices permits encrypted retention of SMS/message/link content only. Users can withdraw at `/profile/feedback`. Administrators reauthenticate to review at `/admin/evaluation/feedback`; only explicitly approved, unexpired samples export. Access expires after 30 days; run the existing Laravel scheduler for daily `feedback:prune` at 00:25 Asia/Amman. No new background scheduler was started. Apply the additive migration with `php artisan migrate --force --path=database/migrations/2026_11_13_000005_create_scan_feedback.php` from `laravel/` (already applied locally). Reports and account exports contain metadata only. See [design, limits and test commands](docs/EVALUATION_LAB_V2_DESIGN.md), [computed synthetic report](docs/EVALUATION_V2_SYNTHETIC_REPORT.json) and [task memory](docs/WORK_LOG.md).

## Optional safe redirect observations

Signed-in users can open `/scan/redirects`, or follow the link from the link scanner. Explicit consent authorizes HTTP/HTTPS destination requests and inspection of `Server`/`X-Powered-By` headers; no cookies/authentication/referer, no rendering/execution, and no raw URL/result storage. A disposable isolated worker follows at most five redirects within five seconds, pins validated public IPs at each hop and verifies TLS. Only headers are read (zero body bytes, below the 64-KiB ceiling). Results show each observed response, final PSL-registered domain when established, and small allowlisted version-free technology hints. Header hints are unverified self-reports, not a technology inventory, vulnerability finding or safety verdict. Partial/blocked/failed checks remain inconclusive. Consent receipts contain no URL. No credit/history/case entry is created. See [redirect design](docs/REDIRECT_ANALYSIS_DESIGN.md) and [technology-hint basis and limits](docs/TECHNOLOGY_HINTS_DESIGN.md). Existing owner-managed engine credential setup is still required; no secret was modified.

## Mobile API v1

Versioned Laravel endpoints live under `/api/v1`, with [OpenAPI JSON](docs/OPENAPI_V1.json) also served at `/api/v1/openapi.json`. Google ID-token exchange validates RS256 signature, issuer, expiry, verified email, exact platform audience and authorized presenter. Configure the separate Android/iOS audience/presenter settings described in [the implementation and release guide](docs/MOBILE_API_V1_DESIGN.md); no `.env` or existing key was changed. Accounts reuse verified Google subject identities, never merge by email alone. Sanctum bearer tokens expire within 30 days, have mobile-only abilities, are stored hashed, and can be revoked via logout or owned token management. Web cookies do not authenticate this API.

Seven scan endpoints reuse the website's service classes, provider consent, metadata recorder and shared account credit/Amman daily quotas. Mobile responses are bilingual normal mode only; no expert JSON/weights/raw headers. `/me`, owned paginated `/history`, consented encrypted push registration `/devices`, categorical owned `/reports`, and `/tokens` are available. Push registration does not enable actual notifications; reports are unverified metadata references, not published fraud claims. Per-token/account/IP limits and consistent no-store error envelopes apply. Account deletion revokes tokens and their linked devices, and existing account exports include only new mobile metadata.

Dependencies: Sanctum 4.4.0 and explicit firebase/php-jwt 7.2.1. Additive migration: from `laravel/`, `php artisan migrate --force --path=database/migrations/2026_11_13_000006_create_mobile_api_tables.php`. Existing Laravel scheduler prunes expired tokens at 00:35 Asia/Amman with 24-hour grace; no worker/account purge is started here. Four existing Laravel framework advisories remain unresolved. Google-only login is **not** an App Store readiness claim: Apple 4.8 generally requires an equivalent privacy-preserving option, commonly Sign in with Apple; in-app account deletion and native privacy/permission flows must also be addressed before release. Read the guide for exact testing commands and operator blockers.

## Scan everything — universal entry

Home, workspace and profile now share one text/file/picture entry. The server detects content first, shows the proposed check and compatible override choices, then requires confirmation. No scan type is chosen upfront. Standalone email addresses always need separate HIBP permission; optional provider/DNS/registration permissions remain independent. Detection reads the first 2 KiB for signatures/finfo, then bounded image/archive/header structures; original extension and client MIME never select the route. Renamed images still decode as images; observed structural contradictions/disguised executables route to risky static-file inspection.

QR + locally extracted screenshot text run applicable checks with one aggregate verdict and per-part evidence, one credit and one metadata-only history record. Raw inputs/results/receipts are not saved. Drag/drop, picker and explicit clipboard paste are supported; keyboard paste/picker work when clipboard permission is unavailable. No uploaded content is rendered or executed. Normal mode uses plain Arabic/English wording; routing confidence/evidence are website expert-only. `/api/v1/scan/auto` shares the same Detector/DetectionResult/UniversalScan services through a detect-then-run contract, documented in [OpenAPI](docs/OPENAPI_V1.json).

Read [the detection table, limits and exact test commands](docs/UNIVERSAL_SCAN.md). No migration, dependency install or npm build is required. Existing owner-managed non-placeholder engine configuration is still required; no secrets were changed. Windows-local OCR was verified with a harmless generated screenshot; other hosts can explicitly report OCR unavailable. Magic bytes do not establish safety or detect every polyglot/embedded threat. Temporary uploads and local extraction files are removed after use; review receipts live only in page/request memory for ten minutes.

## License

MIT License — This is a graduation project.


### Offline weighted link analysis

Link scores, thresholds and Arabic/English evidence are visible in results. Configure weights, TLDs and shorteners in `engine/data/link_rules.json`, then restart the engine. IDN encoding alone is neutral. Official-reference coverage starts with Google and PayPal; a read-only adapter supports verified `official_entities` records when the documented table contract exists. See [link rules, limits and tests](docs/LINK_RULES_DESIGN.md).


### Arabic and English message rules

SMS and Message Lab share hot-reloaded `engine/data/message_rules.json` rules. Arabic/Jordanian normalization retains original Unicode highlight offsets; evidence follows claimed identity, pressure, action and destination. Official entity/domain/optional-phone comparisons never authenticate a sender. Gemini is optional and consent-gated; original text and evidence are excluded from new history/case persistence. Administrators can run the bundled balanced 120-message development benchmark in Evaluation Lab. See [research, limits, commands and measured results](docs/MESSAGE_RULES_DESIGN.md) and the [computed benchmark report](docs/MESSAGE_BENCHMARK.json). Synthetic results are not real-world validation.
