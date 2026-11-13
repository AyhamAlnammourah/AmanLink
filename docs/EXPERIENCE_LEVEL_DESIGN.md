# Normal and expert web presentation (2026-11-13)

Basis: progressive disclosure and WCAG 2.2 guidance on color alternatives,
keyboard access, meaningful headings and native disclosure controls:
- https://www.w3.org/WAI/ARIA/apg/patterns/disclosure/
- https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html
- https://html.spec.whatwg.org/multipage/interactive-elements.html#the-details-element

Add a portable enum `users.experience_level` (normal/expert, normal default) and
a nullable preference-decision timestamp. A nonblocking question appears on the
first authenticated web page until answered/skipped. Skip retains the default;
existing accounts are asked once after this release. Profile/settings can change
the preference later. No OAuth state, callback redirects or permissions change.

Both modes consume the identical engine result through a web-only presentation
service; no second scan, alternate rules, altered verdict or extra provider call.
Normal mode provides a text/icon/color verdict, one or two plain sentences and a
single recommended action. Incomplete checks stay explicit. QR URL previews and
HIBP attribution remain available in normal mode because they are essential
safety/context information, not optional technical features.

Expert mode adds collapsed evidence, weights/sources when actually returned,
registry/DNS/header/file/provider details, source fingerprint and a JSON download.
Missing weights/data are marked not returned, never invented. Displayed raw data
is escaped and secret-redacted. Downloaded JSON is metadata-only: never persist
raw messages/emails/screenshots/files/QR URLs, including in downloaded reports.
Full technical details remain request-only; history cannot reconstruct them.

Use semantic fieldsets/radios/buttons, native details/summary, focus styles,
logical CSS properties and locale-driven `lang`/`dir`. Do not rely on color alone.
Mode changes and skipping require authenticated CSRF-protected web requests.
Expert data/export is rendered only by website controllers, never added to scan
DTO serialization or engine/API contracts. Future mobile clients use normal
presentation and link to the website's authenticated expert experience; there is
no mobile implementation or new `/api/v1` endpoint in this change.

Limits: this preference does not attest expertise, grant admin rights or improve
detection accuracy. Rule-based guidance is not a guarantee. No result payloads
are kept for toggling modes; choose a mode before scanning or rerun explicitly.
Manual accessibility/device testing is still needed beyond automated assertions.

## Implemented journey and boundaries

- Existing and new accounts default to normal. The question is inline and
  nonblocking on authenticated web pages. Choice or skip records
  `experience_level_chosen_at`; subsequent sign-ins do not ask again. Google
  callback/state and intended destinations are unchanged.
- The same preference form appears in Profile and Settings. Its separate
  CSRF-protected request does not consume credits or call the engine. Optional
  Arabic/English controls store a browser-session language preference; locale
  middleware applies it before rendering `lang`/`dir`.
- `App\Services\Web\ScanPresentation` projects the existing result for the two
  layouts; controllers pass it to a shared Blade component. Normal HTML does not
  contain hidden expert JSON or technical data. Expert sections are native,
  initially closed disclosures. Signal weights/sources and fingerprints come
  only from returned fields. History shows saved metadata, never replayed input.
- Read-aloud hooks are preserved. QR full URL previews remain non-clickable and
  untruncated in normal mode; credential-containing values remain redacted.
- JSON download is an explicit browser action, only rendered for expert web
  pages. It uses `ScanRecorder::snapshot()` to reuse the same metadata policy as
  history. Case JSON also requires expert preference and uses metadata-only
  projection. No export route was added to the engine or future API.
- Existing case comparison remains in the expert website. Normal users can
  still view a plain saved result and delete their cases. Preference is a display
  choice, not a new security role; ownership and admin checks remain mandatory.

## Mobile contract

`ScanResultData::toArray()` and the FastAPI result are unchanged, including their
existing evidence semantics. The web presentation DTO/HTML/export is not added
to shared scanner serialization. A future mobile API must expose its normal
summary projection and an authenticated website link (`/profile#experience` or
the owned saved scan page), not embed web expert sections or call case exports.
Do not use user-agent sniffing as authorization. No mobile client or `/api/v1`
exists in this task; this is a boundary for its future serializer.

## Changed files

- Migration `2026_11_13_000001_add_user_experience_level.php`; User model.
- Web services `ExperiencePreferences`, `ScanPresentation`; shared ScanRecorder
  metadata projection; TechnicalResponse inline-secret redaction.
- ExperienceController, ScanController, MessageController, ProfileController,
  CaseController; web routes and `ApplyWebLanguage` middleware/bootstrap.
- New bilingual `lang/{ar,en}/experience.php`; shared preference/result Blade
  components; layout, profile/history, settings, scan/message results, save-case
  and normal-case views.
- `public/css/app.css`, website-only `public/js/experience.js`.
- ExperienceLevelTest, focused legacy technical tests now explicitly choosing
  expert mode, and `tests/browser/experience-export.test.mjs`.

## Verification commands

From `laravel/`: `php vendor/bin/phpunit --exclude-group live-engine`.
From repository root after `docker compose up -d --wait postgres`:
`docker compose run --rm phpunit`.
From repository root:
`node --test laravel/tests/browser/experience-export.test.mjs` and
`node --check laravel/public/js/experience.js`.

The existing Service Worker caches only public assets, not authenticated HTML,
POSTs or scan responses. New expert JS is loaded only in expert result pages,
with a versioned asset URL, and is not added to the offline cache allowlist.
No local/session storage or result cache is introduced.

Manual checks: first login → skip/choose → profile/settings → scan in each mode;
repeat in Arabic and at mobile width. Tab through radios, buttons and disclosures;
use Enter/Space to expand sections, verify full QR wrapping and JSON download.
Changing the mode does not reconstruct an earlier request-only result; change it
before the next scan. Downloaded metadata intentionally omits raw headers and QR
destinations even though they may be inspected in the current expert response.

## Results

- Baseline before this feature: 106 SQLite tests / 1,111 assertions, passing.
- Updated full SQLite suite: 115 tests / 1,231 assertions, passing.
- Updated full PostgreSQL suite: 115 tests / 1,844 assertions, passing (PostgreSQL
  performs additional isolated-test-schema guards).
- Node export tests: 2 passing; JavaScript syntax check passed.
- The new migration was applied successfully to the local SQLite database.
  No `.env`, `APP_KEY`, engine secret, scanner rules or engine/API contracts changed.
- Both PHPUnit suites exclude the opt-in live-engine group. No real provider
  calls, manual screen-reader session or physical phone/download session ran.
- Existing detailed-render tests now explicitly select expert preference; new
  tests assert normal is the default, cannot be overridden by scan form fields,
  and contains no hidden technical result JSON.

The preference change takes effect on the next rendered result, not on already
displayed request-only data. Language selection is per browser session; experience
level persists with the account. Existing legacy administration/auxiliary pages
retain their previous copy; new mode controls and the normal result experience
are bilingual. No native mobile application or mobile serializer was added.
