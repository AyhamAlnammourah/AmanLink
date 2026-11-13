# SQLite → PostgreSQL: rehearsal and cutover

Prepared 2026-11-13. No live data was migrated and no `.env`, application key or
engine shared secret was changed. The current default remains SQLite. This guide
prepares a separate target; the Docker database below is disposable test data.

## Reusable scan boundary

`App\Services\Scan\{LinkScan,FileScan,SmsScan,QrScan,DomainScan,EmailScan,BreachScan}`
map inputs to the unchanged FastAPI contracts. `MessageScan` additionally owns
OCR extraction, expiring/account-bound QR evidence and message analysis;
`PhoneScan` and `ImageScan` wrap the ancillary local checks.

`ScanGateway` owns transport, deadlines, upload stream cleanup and safe failures.
`ScanResultData` validates the existing response shape and contains request-only
results/highlights and optional account-bound case captures (created in services,
not Blade). `PayloadData` and `ImageData` carry non-verdict/binary results.
`ScanRecorder` stores whitelisted metadata in one transaction; existing model
events still send consented family alerts. JSON is encoded once by the model
cast. No scanner rules or Python API contracts were changed.

Example for a future API action, after request validation and the same auth,
throttle, suspension and `scan.quota` middleware used by the website:

This illustrates service reuse for a generic API, not a mobile response contract.
For the future mobile client, use a normal-summary serializer and an authenticated
website link for expert tools; never return raw web expert details to mobile.
See `EXPERIENCE_LEVEL_DESIGN.md`. Scan DTO serialization remains internal and
does not by itself determine the public API's response projection.

```php
$scan = app(\App\Services\Scan\LinkScan::class)->scan(
    $validated['url'], (bool) ($validated['consent'] ?? false), $authenticatedUser
);
return response()->json($scan->toArray())->header('Cache-Control', 'no-store');
```

Services accept explicit actors and do not read `Auth`, `Request` or sessions.
Without an actor they do not save history. These are internal application
services, not public endpoints: callers must validate input and enforce auth and
quotas. `ScanFailure` is an explicit unavailable result; it must never be converted
to a clean verdict. Do not log/persist the DTO or error request/response bodies.

## SQLite settings now

`config/database.php` uses the installed Laravel 11 connection support for
`journal_mode=WAL` and `busy_timeout=5000` milliseconds, applied on connection.
Real file and memory connections have regression tests. WAL is persistent for
file databases; memory databases correctly report `memory`, not `wal`. The busy
timeout must be applied again on reconnect. WAL sidecars are ignored by Git.

WAL still permits only one writer. Keep transactions short and the database on
local storage, not a shared network filesystem. Do not copy a live `.sqlite`
file while ignoring its WAL; use SQLite's backup API or stop all writers first.

## Local PostgreSQL tests (no environment file edits)

Requirements: Docker Desktop with Linux containers, existing Composer vendor
dependencies. The Docker PHP image includes `pdo_pgsql`, `pdo_sqlite`, XML and
mbstring; the host PHP installation is left alone.

From the repository root:

```powershell
docker compose up -d --wait postgres
docker compose build phpunit
docker compose run --rm phpunit
```

`postgres:17-alpine` uses `amanlink_testing`, bound only to
`127.0.0.1:55432`, with a clearly marked disposable local credential. Data is on
tmpfs: stopping/removing the service discards it. Never use this database for
real users or as a migration destination. Application source is mounted read-only;
test logs/cache/view files live on container tmpfs. The engine test fixture mount
contains synthetic fixtures; no live engine or provider is contacted.

`phpunit.pgsql.xml` selects the test database and the same existing synthetic
test-only encryption key used by `phpunit.xml`. This does not change the real
application key. Every test gets a separate random `amanlink_test_*` schema;
the schema is dropped after the test. Guards require testing mode, an explicit
PostgreSQL-test opt-in, the exact test database name and no URL override. No
`migrate:fresh` or table resets touch the public/application schema.

For host PHP with `pdo_pgsql`, set process-only `DB_HOST=127.0.0.1`,
`DB_PORT=55432`, `DB_USERNAME=amanlink_test`, `DB_PASSWORD=local-test-only` and run
`php vendor/bin/phpunit --configuration phpunit.pgsql.xml --exclude-group live-engine`
from `laravel/`. Restore those process variables afterward. The default command
`php vendor/bin/phpunit --exclude-group live-engine` remains isolated SQLite.

Stop only this test environment when finished:

```powershell
docker compose down
```

## Rehearsal with a separate durable target

1. Provision a persistent PostgreSQL staging database with a least-privilege
   application role, TLS with certificate verification for remote connections,
   UTC database sessions and an empty schema. Inject `DB_CONNECTION=pgsql`,
   `DB_HOST`, `DB_PORT`, `DB_DATABASE`, `DB_USERNAME`, `DB_PASSWORD` through the
   deployment environment. Do not edit the existing local `.env` for rehearsal.
   Remove stale `DATABASE_URL` or cached configuration overrides deliberately;
   never print connection strings or credentials in diagnostics.
2. Back up the existing SQLite database consistently, including WAL state, and
   verify restoration on a separate copy. Back up application secrets securely
   outside the repository. Retain the **exact existing `APP_KEY`**, cipher and
   engine secret. Never run `key:generate` as part of migration.
3. In a separate staging application instance, run `php artisan migrate --force`
   against the empty staging target. The existing Schema Builder migrations are
   portable and their rollback/rebuild is tested on both databases. Do not load
   a SQLite SQL dump into PostgreSQL or edit already-applied migration history.
4. Audit a consistent source snapshot with a private import tool. Report only
   row counts and validation failure counts; never dump user records, ciphertext,
   provider secrets or raw scan contents into logs/reports. Reject inconsistent
   records rather than coercing them silently. Resolve privacy violations in
   legacy rows before import, without writing raw scanner inputs to new storage.
5. Import parent records before children, retaining primary/foreign keys and
   timestamps. Copy `service_credentials.secret`, `scan_cases.snapshot`,
   `evaluation_runs.report`, and encrypted community-report columns as **raw
   stored ciphertext** using query-builder/raw-row inserts, not encrypted Eloquent
   setters (which would encrypt ciphertext again). Do not decrypt into export
   files. Copy nullable fields as actual null, not empty strings or text `null`.
6. Validate counts, references, identities and metadata semantics, then reset
   PostgreSQL-generated ID sequences. In a PostgreSQL-only migration tool, use
   `pg_get_serial_sequence`/`setval`: for a nonempty table set the sequence to its
   greatest existing ID with `is_called=true`; for an empty table reset to 1 with
   `is_called=false`. UUID notification/capture values have no integer sequence.
   Do not add this database-specific maintenance SQL to normal app queries.
7. Verify encrypted provider fields can be read in memory under the unchanged
   key without printing them. Check login, history ownership, case exports,
   family alerts, Amman-midnight quota reset, deletion cleanup and all scanner
   routes. Use synthetic scans; keep external checks disabled unless separately
   consented. Existing tests include ciphertext-copy round trips and JSON queries.

## Type/semantic checklist

| Data | Migration rule |
| --- | --- |
| Booleans | SQLite commonly stores 0/1; PostgreSQL has real boolean columns. Normalize to bool using known allowed source values; reject arbitrary strings. |
| Integer IDs, credits, limits | Validate integer range, foreign keys and nonnegative application limits; PostgreSQL rejects SQLite's loosely typed text. Unsigned Laravel types do not imply PostgreSQL unsigned constraints. |
| JSON metadata | Validate UTF-8 and JSON. New scan details are JSON objects encoded once. Older rows may contain a JSON-encoded string containing another JSON document: normalize only after validating that the inner value is an allowed metadata object. Never decode encrypted text as JSON. |
| Notification `data` | Laravel's existing column is TEXT containing JSON. Do not apply PostgreSQL JSON operators to it. Family-alert cleanup now decodes bounded batches portably. |
| Text/varchar/enum | Check declared lengths, NUL characters, allowed scan types/verdicts and valid encoding. SQLite may have accepted values PostgreSQL rejects. Do not truncate silently. |
| Timestamps | Existing database timestamps represent UTC; preserve UTC values. Display/quota calendar days stay `Asia/Amman`, using the IANA name. Reject invalid/zero dates. |
| Email/unique identities | PostgreSQL text comparisons and uniqueness are case-sensitive by default. Audit case variants of normalized emails/provider identities before import; do not merge accounts automatically. |
| Foreign keys | Preserve parent IDs and ordering, verify orphan counts and cascade/null-on-delete semantics. SQLite may historically have had enforcement disabled on some connection. |
| Ciphertext | Preserve byte-for-byte as TEXT under the same key/cipher. Verify decryption privately; rotating the key is a separate operation. |

## Cutover and rollback

Schedule a short write pause. Stop web workers, background writers and scheduled
purges; take a final consistent source snapshot and repeat the validated import
into the durable target. Check counts and integrity before switching the
deployment database configuration. Restart workers with the unchanged secrets
and clear/rebuild only that deployment's config cache. Watch generic error/count
metrics without logging scan contents.

Keep the original SQLite snapshot read-only. If validation fails before writes
resume, switch the deployment back to it. After new PostgreSQL writes occur,
switching to an old SQLite snapshot loses those writes: stop writers and reconcile
them first. No automatic production import/cutover is included in this task.

## Sources and limits

- [Laravel 11 database support](https://laravel.com/docs/11.x/database)
- [Laravel 11 Schema Builder](https://laravel.com/docs/11.x/migrations)
- [SQLite WAL](https://www.sqlite.org/wal.html), [busy timeout](https://www.sqlite.org/pragma.html#pragma_busy_timeout)
- [PostgreSQL data types](https://www.postgresql.org/docs/current/datatype.html)
- [PostgreSQL sequence reset](https://www.postgresql.org/docs/current/functions-sequence.html)

Tests cover clean synthetic data, not the quality of historical production rows,
cross-process contention or production database load. The live-engine test group
is opt-in; regular PHPUnit uses synthetic HTTP fixtures, never invented scanner
logic. Preserve this distinction when presenting results.

## Verification record

- Baseline SQLite: 97 tests / 759 assertions, passing before refactoring.
- Final SQLite: 106 tests / 1,111 assertions, passing.
- Final PostgreSQL: 106 tests / 1,697 assertions, passing. PostgreSQL guards
  make additional database-isolation assertions, so assertion counts differ.
- PostgreSQL Docker server: 17.11, session timezone UTC. The complete suite is
  executed against per-test schemas, including migration rollback/rebuild,
  quota boundaries, alerts, JSON metadata and unchanged-key ciphertext copies.
- Local SQLite settings verified on the existing connection: `wal`, 5,000 ms.
- Regular suites exclude `live-engine`; no provider requests or live data import.
- Docker Compose configuration validation passed. Test containers were removed
  after verification; rebuild/start them with the commands above when needed.

ملخص: تبقى قاعدة SQLite الحالية والسرّ المشترك ومفتاح التطبيق دون استبدال.
تُستخدم PostgreSQL هنا للاختبارات المعزولة فقط. يتطلب نقل البيانات الحقيقي
نسخة احتياطية متسقة، وتدقيق الأنواع والمراجع، ونسخ القيم المشفرة كما هي تحت
المفتاح نفسه. لا تنقل بيانات المستخدمين إلى قاعدة Docker المؤقتة.
