# Data rights — 2026-11-13

TODO-LEGAL-REVIEW: policy/rights wording and operator response process require supervisor/counsel review.

## Basis and limits
- [OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html): sensitive operations require recent reauthentication and session rotation.
- [Google OpenID Connect reference](https://developers.google.com/identity/openid-connect/reference): `select_account` explicitly selects an account. Google can reuse its existing session; this does **not** guarantee a password/MFA prompt. Do not claim password freshness. We require a newly initiated state-bound OAuth exchange and the exact same verified Google provider ID, with a five-minute intent and five-minute export authorization. Normal sign-in / remember-me / dev login never grant this authorization. Existing OAuth state validation remains enabled.
- Existing Jordan PDPL research and draft notices: docs/LEGAL_INFORMATION_DESIGN.md. No new statutory deadline asserted.

## Implementation
Add a private account-data page with JSON/CSV streaming and no stored export files. Export a fixed schema: profile fields, every own history record's basic metadata, own case metadata, consent receipts and own categorical privacy requests. Do not serialize User/model arrays, provider credentials/IDs, remember tokens, sessions, case snapshots/titles, raw summaries, raw inputs, query URLs or other users' data. CSV escapes formula-like values. UTC storage and Asia/Amman presentation; counts and paging are not silently truncated. Existing history and case download routes also require recent verification; legacy exports use a fixed safe projection.

Add append-only consent receipts (user, type, policy version, timestamp, granted/withdrawn). Policy acknowledgment and withdrawal are atomic with receipts. Withdrawal identifies the acknowledged policy version, even if a new version exists. Provider receipts represent permission for one submitted operation, not proof a provider was actually reached or a standing authorization. Record before dispatch, with no payload/hash/URL/email; a receipt failure prevents provider dispatch. Service-layer recording supports future API reuse. Existing broad per-scan opt-in bundles are recorded by their actual provider scope. No historical receipts are invented. Browser-only password range checks record a categorical consent receipt through a CSRF-protected same-origin endpoint before contacting HIBP; no password, hash, prefix or result is sent to Laravel. Failure to record blocks the external check. Direct engine clients outside Laravel are not included in the website consent ledger.

Reuse the existing authenticated categorical rights form/admin inbox instead of duplicating it. Add confirmation information to the account page linking the existing deletion action; keep its phrase/checkbox, verified Google restriction, admin protection and 14-day restoration/purge behavior. No live account purge is executed in this task.

Tests: same-account/state/expiry reauthentication and errors, no authorization from ordinary login, private export ownership and secret/raw-field exclusion, CSV injection, consent atomicity/provider opt-in/no payload retention, rights form/admin authorization, confirmation/deletion restoration boundary. Run full PHPUnit regression and relevant Node privacy tests. Consent receipts cascade on final account purge; they cannot contain secrets or raw scan content. OAuth provider outages leave exports locked.

## Verification commands and manual flow

From laravel: `php vendor/bin/phpunit --exclude-group live-engine --no-progress`; focused: `php vendor/bin/phpunit --filter DataRightsTest --no-progress`.
From repo root (PowerShell): `node --test (Get-ChildItem laravel/tests/browser -Filter '*.test.mjs' | ForEach-Object FullName)`.
Disposable PostgreSQL: `docker compose up -d --wait postgres`, then `docker compose run --rm phpunit php vendor/bin/phpunit --configuration phpunit.pgsql.xml --exclude-group live-engine --no-progress`, then `docker compose down` (AmanLink test containers only).

Local migration: `cd laravel` then `php artisan migrate --force --path=database/migrations/2026_11_13_000004_create_consent_logs.php`.

Open `/account/data`, initiate verification, select the same verified Google account, then download JSON/CSV within five minutes. Test stale or different-account confirmation leaves downloads locked. Review deletion consequences and confirm with DELETE + checkbox only when genuinely requesting deletion; do not delete a real account to test this change. Submit a categorical rights request through `/privacy#request-form`; an authorized admin reviews it at `/admin/legal`. Check the exported consent records without entering real secrets. Real OAuth/provider calls were not used in automated tests.

Final results: full SQLite suite 153 tests / 1726 assertions; final combined data-rights/legal tests 28 / 407; full PostgreSQL suite 153 / 2453 and final focused data-rights tests 17 / 250; Node 14 tests passed. The two final tests were verified in focused runs on both databases after the full regressions. No Python changes; engine tests were not rerun for this task. No comprehensive visual/accessibility audit was claimed. See WORK_LOG.md for the complete changed-file list and operator limitations.
