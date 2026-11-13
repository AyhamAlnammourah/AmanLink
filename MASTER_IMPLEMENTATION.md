# Master checklist — implementation status

This tracks the user-approved `amanlink_master_codex.md` blueprint. The active URL remains **http://localhost:8080** and the Google callback remains **http://localhost:8080/auth/google/callback**. No public tunnel is needed or started.

## Existing capabilities verified

| Requirement | Implementation and limits |
|---|---|
| Core seven scanners | Laravel → private FastAPI bridge, consent-gated reputation/model calls. Automated vendor tests use mocks; availability/billing depends on real provider credentials. |
| SMS explanations | Arabic/English local evidence plus validated Gemini quotes with external consent; not a calibrated trained classifier. |
| Family Circle | Two-party invitation/acceptance, revocation, private durable database alerts; visible-site polling, not email/push. |
| Technical view | Escaped structured engine response with sensitive fields redacted, not the complete vendor payload. |
| Threat dashboard | Chart.js distribution/daily charts and red-result domain counts; admin-only, aggregate cache 20 seconds. |
| Processing privacy | Ordinary uploads are not stored by the controllers; PHP removes request upload temporaries, image scrub/inspection operate in memory, OCR uses a temporary-directory context that removes images on success/failure. Raw request fields are excluded from validation-session flashes. Optional evidence cases and explicitly submitted community reports retain user-consented data encrypted at rest. |
| Incident response | Type-specific next steps plus the new interactive checklist. |

## Newly implemented checklist

| Requirement | Where / behavior |
|---|---|
| URL syntax suggestions | Link form parses syntax and offers HTTPS normalization without labeling bare domains as phishing. Server still validates independently. |
| Live camera QR | QR page uses WebRTC + locally bundled jsQR. Start/stop, local frame processing, decoded-content review, optional device-supported flashlight. No links are opened. |
| Advanced screenshot OCR | Existing Windows OCR extracts Arabic/English locally into an editable textarea. Windows language packs are required; a different OS needs an OCR adapter. |
| Link defanging | User-facing findings/transcripts convert target links to `hxxps://example[.]com`; raw technical JSON remains escaped, non-clickable evidence. |
| Phone reputation | Safety hub phone keypad → Python format normalization + counts of administrator-reviewed local reports. No external phone intelligence provider is connected. Reserved fictional +12025550199 is clearly marked as a synthetic fixture, not real intelligence. |
| EXIF inspection/removal | `/privacy/image`: JPEG/PNG/WebP, 5 MB input, 20 MP, in-memory metadata inspection, orientation-preserving clean PNG download. EXIF/GPS/comments/profiles are not copied. GPS coordinates are not displayed. Output capped at 16 MB. Visible personal content is not anonymized. |
| Deep file inspection | Content signatures for PE/ELF/PDF/images/ZIP/Office/OLE/RTF, content-extension mismatch and disguised executable checks. No execution or archive extraction. Limited signature recognizer, not libmagic or full format verification. Ordinary multiple-dot names and small files are not automatically treated as malware. |
| Wi-Fi QR | Parses escaped fields, flags open/WEP/missing-password declarations, masks Wi-Fi passwords and authenticator secrets. Does not join networks or verify access points. |
| Voice input | Safety hub dictation uses browser SpeechRecognition when available; review before normal message analysis. Browser speech service may process audio externally, with explicit UI consent. Typed fallback. This is not a general-purpose conversational assistant. |
| Caregiver setup | Three-step UI applies 200% content text, simpler guidance, and automatic short-summary TTS after consent; Family Circle consent remains separate. |
| Read aloud / OTP audio | Browser SpeechSynthesis, stop control, Arabic/English language selection. Numeric strings hidden by default; user can opt in to digit-by-digit message reading. Auto-read does not override browser activation restrictions. |
| Font scaling | Account-bound 100–200% slider with live preview, responsive single-column large-text layout. |
| Incident checklist | Local-only choices for sharing a secret, paying, running a file, or not interacting; tailored next steps, no answers stored. |
| Anonymous community reports | `/report` stores no account ID, encrypts target/description, holds pending reports for admin review. This does not promise network-level anonymity; approved claims are not independently verified fraud. |
| Takedown simulator | Generates an escaped, defanged draft marked SIMULATION / NOT SENT. No provider lookup or transmission occurs. |
| Scam learning game | Fictional exercises, explanations, durable per-account answers, streaks and badges derived from saved progress. A question awards progress once. |
| Data export / deletion | Private history JSON and printable HTML (browser Save PDF); existing CSV and detailed-case JSON remain. Account soft-deactivation, Google restoration within 14 days, explicit final-purge command. Cleanup scheduler enabled on this local installation after the user's specific approval. |
| Offline PWA | Manifest/icons/service worker cache only a fixed public-asset allowlist. Offline QR-image decoding and Wi-Fi parsing work in the tab; no authenticated HTML, histories, API results, POST data, screenshots, or transcripts are cached or queued. Visit once online first. |
| Rate limiting | Per-account scan throttling before credits are debited, separate OAuth/report/tool limits, HTTP Retry-After-driven countdown. Application throttling is not protection against every form of volumetric DDoS. |
| Custom errors | Standalone 404/429/500/503 pages, safe reference IDs, no dependence on an authenticated session or database while rendering the error page. |

## Account cleanup operation

The user explicitly approved activation on November 8, 2026. `ACCOUNT_PURGE_ENABLED=true` is set in the local `.env`. `start.ps1` starts/reuses the verified local scheduler when configured; `-EnableAccountCleanup` is the explicit opt-in override for another installation. It runs `accounts:purge --confirm` once per minute while the application/device is running.

Only soft-deleted users with an explicit `deletion_requested_at` at least 14 days old qualify. Active users and more recent deletion requests are excluded. Accounts can be restored only by signing in with the same Google provider identity before expiry. Final cleanup cascades account-owned data and removes attributable database notifications. Previously downloaded reports or independent anonymous reports cannot be removed by deleting an account.

`php artisan accounts:purge` without `--confirm` does nothing. Keep the existing APP_KEY stable for encrypted stored data. Do not run the confirmed purge on a database you have not intended to clean.

## Verification

- Laravel feature suite: consent, user isolation, profile/history/cases, report encryption/moderation, account soft-delete/restore, guarded purge/cascades, learning duplicate submissions, reading preferences, 404/500 secrecy, and rate-limit credit behavior.
- Python suite: fake PE disguised as PNG, signature mismatches, ordinary multiple-dot filenames, Office ZIP recognition without extraction, metadata/comment removal and orientation, Wi-Fi/authenticator secret masking, payload endpoints, existing OCR/URL/message/evaluation regressions.
- Live integration suite: actual Laravel → Python checks, including camera-decoded Wi-Fi payload, image metadata removal, synthetic phone lookup, and labeled evaluation.
- Browser check: local jsQR decoded the synthetic image and displayed `hxxps://example[.]com` without opening it. Physical camera/flashlight/microphone and audible output still depend on user hardware, permission, and browser support; they were not activated automatically during testing. Airplane-mode behavior should be checked on the target presentation device after the shell has cached online.

```powershell
# From laravel (tests enforce in-memory SQLite)
php vendor/phpunit/phpunit/phpunit --exclude-group live-engine
$env:AMANLINK_LIVE_ENGINE='1'
php vendor/phpunit/phpunit/phpunit --group live-engine
# From engine
.\venv\Scripts\python.exe -m unittest discover -s tests -q
```

Independent real-world labeled evaluation, training an Arabic classifier, and research-grade cross-image campaign clustering remain separate research work. The synthetic fixtures, game, phone demo, and simulator do not establish real-world detection accuracy or successful real takedowns.
