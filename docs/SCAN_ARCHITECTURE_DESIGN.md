# Reusable scan services and database portability

Design basis (2026-11-13): Laravel 11 container/service injection, HTTP client,
database connections and Schema Builder; the installed framework's SQLite
connection already supports `journal_mode` and `busy_timeout`. SQLite documents
WAL as persistent journaling and busy timeout as connection-specific. PostgreSQL
enforces column types, constraints and JSON validity more strictly than SQLite.

References:
- https://laravel.com/docs/11.x/container
- https://laravel.com/docs/11.x/database
- https://laravel.com/docs/11.x/migrations
- https://www.sqlite.org/wal.html
- https://www.sqlite.org/pragma.html#pragma_busy_timeout
- https://www.postgresql.org/docs/current/datatype.html
- https://www.postgresql.org/docs/current/functions-sequence.html

## Boundaries

One service per scan type in `App\Services\Scan` owns engine request mapping,
response validation, privacy-safe metadata persistence and scan-specific context.
Immutable DTOs carry request-only results; they are not stored or logged.
Controllers validate HTTP input and choose views/status/headers. Blade keeps its
existing presentation contracts. Reusable services take explicit user context,
not `Request`, `Auth` or session state, so a future API can invoke the same code.
Transport/engine errors become safe bilingual exceptions, never invented results.
Screenshot extraction, message QR-evidence verification and phone lookups follow
the same boundary. Preserve consent, quotas, alerts and upload stream cleanup.

Use Laravel's driver-aware connection settings for SQLite WAL and a 5,000 ms
busy timeout. In-memory SQLite cannot use WAL; test both real temporary files
and memory connections. No SQLite-specific SQL in migrations or application
queries. Add PostgreSQL configuration and isolated local Docker test services.
Tests must use disposable in-memory SQLite or per-test PostgreSQL schemas in an
explicitly named test database; never reset or migrate the user's live database.

## Migration assumptions and limits

This prepares and tests schema/query portability; it does not migrate live data.
Do not change `.env`, `APP_KEY` or engine secrets. Ciphertext must be copied as
raw database values under the unchanged key, not passed through encrypted model
setters. A migration rehearsal must audit booleans, integers, JSON, lengths,
unique identities, foreign keys and timestamps, preserve IDs and reset generated
sequences. WAL improves concurrency but still allows only one SQLite writer.
Keep original data and a verified restore path until migration is validated.
Actual PostgreSQL execution depends on a usable Docker daemon and image access;
report real results or an explicit environment blocker.

## Implementation and verification

Baseline before changes: SQLite PHPUnit 97 tests / 759 assertions, all passing.
Final runs: SQLite 106 tests / 1,111 assertions; PostgreSQL 17.11 106 tests /
1,697 assertions; all passing. Both exclude the opt-in `live-engine` group.
Commands: from `laravel/`, `php vendor/bin/phpunit --exclude-group live-engine`;
from repository root, `docker compose run --rm phpunit` after the build/start
steps in `POSTGRESQL_MIGRATION.md`. Compose validation also passed. PostgreSQL
assertion counts include additional test-database guards.
The local SQLite connection was verified after configuration with
`journal_mode=wal` and `busy_timeout=5000`; no user records were queried.

PostgreSQL testing exposed a real portability bug: Laravel's notification `data`
is TEXT, so `data->member_id` compiled to an invalid PostgreSQL JSON operator.
`FamilyAlerts::removeMemberAlerts()` now decodes bounded batches of known family
alerts and deletes matching IDs with portable Query Builder operations. Existing
Schema Builder migrations did not require dialect-specific rewrites. Test
schema discovery also now uses the same configured search path as the queries.

New scan metadata is stored as an array through the model cast, avoiding the
old double-JSON encoding. Existing stored rows are not rewritten. Quotas remain
middleware; future API routes must apply the same authentication and quota
middleware. No public API endpoint was added.

Changed files:
- `laravel/app/Services/Scan/`: ScanService, ScanGateway, ScanRecorder,
  ScanFailure; ScanResultData, PayloadData, ImageData DTOs; LinkScan, FileScan,
  SmsScan, QrScan, DomainScan, EmailScan, BreachScan, MessageScan, PhoneScan,
  ImageScan.
- Controllers: ScanController, MessageController, ImagePrivacyController,
  SafetyController (phone action).
- Blade: `components/save-case.blade.php`, `scan/result.blade.php`,
  `message/result.blade.php` now receive the signed case capture from the DTO;
  Blade no longer creates encrypted/account-bound captures itself.
- `laravel/app/Services/{FamilyAlerts,MessagePrivacy}.php`,
  `laravel/app/Models/User.php`, `laravel/config/database.php`,
  `laravel/lang/{ar,en}/scan_service.php`.
- `laravel/tests/TestCase.php`, existing Feature/Integration PHP tests (shared
  database isolation), `tests/Feature/ScanServiceArchitectureTest.php`,
  `tests/Feature/SqliteConnectionSettingsTest.php`.
- `laravel/phpunit.pgsql.xml`, `docker-compose.yml`,
  `docker/{phpunit.Dockerfile,phpunit-entrypoint.sh}`, `.gitignore`, `README.md`,
  this note and `docs/POSTGRESQL_MIGRATION.md`.

No engine modules, production secrets, `.env` files or existing migration files
were changed. All provider calls in regular PHPUnit are
synthetic test transports; production scanners still use the actual engine.

Known limits: no live data migration, live-engine/provider test, load test or
production contention test. SQLite remains single-writer. Notification cleanup
uses bounded memory but scans family alerts linearly; a future indexed member
reference can improve very large installations. Docker test storage is volatile.
