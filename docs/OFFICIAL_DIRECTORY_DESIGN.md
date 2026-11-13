# Small sourced official directory (2026-11-13)

Basis: manually curated first-party corporate contact/domain information, or the
Central Bank of Jordan licensed-bank directory. Unicode lookalikes reuse the
existing pinned UTS #39 data and offline Public Suffix List, not popularity ranks.
References: https://unicode.org/reports/tr39/ ; https://www.cbj.gov.jo/ ;
https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html

The CBJ source discovered for manual review is its
[Banking Sector Guide](https://www.cbj.gov.jo/EN/Pages/Bankingsectorguide), not a
popularity list. Do not copy personal names from that page. No bank data was
imported during this task and no claim of legal certification is made.

## Operation

After `php artisan migrate --force`, run from `laravel/`:

```powershell
php artisan db:seed --class=Database\Seeders\OfficialDirectorySeeder --force
```

`data/entities/*.csv` has five entity templates and empty domain/phone/channel/
note templates. CSV imports never publish or overwrite existing records, even
if a CSV contains a verification date; human review through the administrator
workflow is required. Replace TODO names with the real bilingual corporate
name, add the real HTTPS source URL and sourced references, then attest to
first-party provenance, public corporate data and health-check permission.
Placeholder rows intentionally have null verification dates and no source URLs:
they are drafts, not exceptions that can appear as verified public data.

Open `/admin/directory` as the existing verified Google administrator. Create,
edit and delete entities and each reference type there. Edits revoke publication.
Every source URL used for publication must belong to a listed corporate domain
(or its www alias), or the CBJ banking guide for banks. This validates source
host scope, not legal ownership: the administrator must actually read the pages.
Public `/directory` supports name/type/country filters and Arabic/English links.
Only verified entities and verified references appear. Public reports contain a
category only; no user IDs, IP addresses, emails or free text are saved with them.
Administrators can mark reports reviewed; an untrusted report cannot demote a
published company automatically.

Laravel's monthly schedule runs `directory:check-domains` on day 1 at 03:15
`Asia/Amman`. Keep the existing Laravel scheduler running (for development,
`php artisan schedule:work`) and the Python engine available. Manual command:

```powershell
php artisan directory:check-domains
```

Do not run that command as a proxy to arbitrary input URLs: only verified,
consented corporate hostnames are selected. It makes DNS requests (3-second
resolver lifetime per A/AAAA query) and at most four HTTPS HEAD hops (4-second
socket operations), with a 65-second Laravel request timeout. It does not call
providers through public scans. A separate worker has a 24-second hard process
deadline, preventing slow TLS/header trickling or a native resolver stall from
leaving abandoned work in the engine. The worker is killed on expiry. It does not call
VirusTotal, Gemini, HIBP or Safe Browsing. HTTPS connects to a validated public
resolved IP while SNI and TLS certificate verification retain the hostname.
Only approved hostnames or their www aliases can receive the request. Response
bodies are never read or retained. Redirect paths are hashed, queries omitted;
host/path/status changes flag review. A first successful observation establishes
a health baseline, not a verification claim. Human reapproval resets that baseline.
Failures do not renew verified_at and no maintenance code deletes rows.

## Matching contract

`App\Services\Directory\DirectoryMatcher::match_domain($domain)` invokes the
authenticated internal engine matcher with the same verified reference snapshot
used by website scanners. It returns `status=ok` plus `match=exact|lookalike|none`,
bounded matches and bilingual guidance. An exact match is a listed hostname;
unlisted legitimate subdomains are not implicitly verified or flagged merely for
being subdomains. Lookalikes reuse IDNA, offline PSL and pinned Unicode confusables.
Infrastructure/invalid-input states return unavailable/inconclusive and null match,
never a fabricated `none`. No submitted domain is visited by matching.

`match_phone($number)` normalizes spaces, punctuation and Arabic/Persian digits,
then checks approved corporate numbers/short codes locally. It does not guess a
missing international prefix and never claims to verify a caller. The bridge is
bounded to 64 entities / 20 domains and phones each and its existing 16 KB header;
truncation is disclosed. Legacy unsourced `official_entities` tables are ignored.
Existing bundled lexical references remain separate from this public directory.

## Changed files and testing

- Portable directory migration; Entity/EntityDomain/EntityPhone/
  EntityReportingChannel/EntityNote models; CSV seeders and `data/entities/*.csv`.
- DirectoryRecords, DirectoryCatalog, DirectoryMatcher, DirectoryMaintenance;
  OfficialEntities bridge; RecheckDirectoryDomains job and console schedule.
- Public/admin controllers and routes, three directory Blade views, bilingual
  directory translations, navigation links.
- Engine `core/directory_matcher.py`, `core/directory_health.py`, two authenticated
  internal endpoints, `tools/directory_health_worker.py` and fingerprint tracking;
  no existing scanner API contract was changed.
- OfficialDirectoryTest, normalized-schema WeightedLinkTest and Python directory
  tests. Synthetic transport/DNS fixtures are test-only, never production verdicts.

Commands: `php vendor/bin/phpunit --exclude-group live-engine` from `laravel/`;
`docker compose run --rm phpunit` from root with test PostgreSQL started; and
`.\venv\Scripts\python.exe -m unittest discover -s tests` from `engine/`.

Limits: no real company is seeded/verified, no live network probes were performed
by tests, and no manual browser/accessibility session was run. Matching is not
ownership proof or ML; unsupported phone formatting, unknown PSL suffixes,
confusables and short/generic brand names can cause misses or resemblance alerts.
HEAD rejection/CDN blocks/outages may require benign manual review. No automatic
scraping, legal certification, logos, popularity-based authority or third-party
directory data. Files `.env`, APP_KEY and engine secrets remain untouched.

## Verification results

- Baseline: SQLite 115 tests / 1,231 assertions, passing.
- Full SQLite: 122 tests / 1,294 assertions, passing.
- Full PostgreSQL: 122 tests / 1,924 assertions, passing; final directory-focused
  PostgreSQL checks: 7 tests / 85 assertions, passing.
- Full Python: 160 tests, OK, one opt-in live RDAP test skipped.
- Actual isolated-worker smoke test with invalid input returned review/invalid
  without DNS or HTTP requests. Real TLS/DNS tests use recorded synthetic mocks.
- Local migration and explicit seeder completed; verified counts: five
  TODO-VERIFY entities, zero published. No real companies were approved.
- `schedule:list` confirmed monthly registration; executing the Laravel scheduler
  and restarting a running engine after deployment remain operational steps.
- PostgreSQL test containers are disposable and removed after verification.

Re-seeding is idempotent and does not overwrite owner edits. Replace initial
placeholders through the admin editor (or import real rows with distinct seed
keys), then perform manual source review; CSV dates never approve a record.

Five CSV starter entities are deliberately TODO-VERIFY placeholders, not real
companies or evidence. Source/date columns are present but empty in drafts;
inventing a verification date would be dishonest. Publication/matching requires
real source_url, verified_at and an administrator's explicit first-party/CBJ
attestation for the entity and every published reference. No placeholder domain,
phone or reporting endpoint is seeded. No logos, personal contacts or popularity
datasets. Verification is a human provenance review, not automated ownership proof.

Normalized tables are portable across SQLite/PostgreSQL. Edits invalidate approval;
retired/review/draft records are excluded from public and scanner references.
Admin CRUD covers entities, domains, organization phones, reporting channels and
bilingual notes. Errors submitted publicly contain categorical metadata only,
no names, email, text message, URL input or uploaded evidence. Rate-limit reports.

The existing scoped X-Official-Entities bridge is populated from verified rows.
Matching reuses engine IDNA/PSL/confusable functions without visiting input URLs.
Exact means a listed hostname (not arbitrary subdomains); lookalikes use bounded
edit distance, homoglyph skeletons and brand-in-subdomain. None means no match
in this small directory, never safe/malicious. Phone equality cannot authenticate
a caller: numbers can be spoofed. Infrastructure failure is unavailable, not none.

Monthly Amman-time maintenance checks only approved corporate domains after the
admin authorizes public-site health checks. DNS and HTTPS HEAD probes have hard
timeouts/hop limits; block private/reserved addresses, pin resolved IPs while
retaining TLS hostname verification, and never follow redirects to unapproved
hosts. Store only observed host/status metadata, not response bodies/redirect
query strings. Changed redirects, DNS failures and timeouts flag human review;
never delete records or automatically renew verified_at. Running Laravel's
scheduler and the engine remains an operational prerequisite.
