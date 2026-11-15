# Front-end design corrections (2026-11-15)

## Scope

A design-only pass over the Laravel Blade views and the single local stylesheet.
No controller, service, model, migration, route, configuration, `.env`, engine
module, or database content was changed. The change set is limited to
`laravel/public/css/app.css`, `laravel/resources/views/**` and one PHPUnit
feature test plus this note.

The request described errors "from colour to page order, right-to-left and
top-to-bottom". The audit below maps those symptoms to concrete defects.

## Research basis and references

- **Bidirectional text.** W3C "Structural markup and right-to-left text in HTML"
  and "Inline markup and bidirectional text in HTML": direction belongs on the
  document root (`<html dir>`), and Latin data (URLs, e-mail addresses, hashes,
  phone numbers) must be isolated with `dir="ltr"` / `unicode-bidi:isolate`.
  A hardcoded `dir="rtl"` on a content element inside an English/LTR document
  reverses punctuation and alignment incorrectly.
- **WCAG 2.2 SC 1.4.3 Contrast (Minimum).** Light chips/active pills carrying
  near-white text were effectively invisible; the fix uses dark ink on light
  surfaces. This is a contrast correction, not a completed WCAG conformance
  audit — no automated contrast measurement or assistive-technology review was
  run.
- **CSS Writing Modes / logical properties.** `inset-inline-start`,
  `margin-inline`, `border-inline-start`, `text-align:start` are already used in
  this stylesheet. The new rules keep that pattern and add explicit RTL
  overrides only for physical decorative transforms that do not auto-mirror.
- **CSS Grid `order`.** Grid items can be reordered visually without changing
  DOM order. The report page had its notice before its `<h1>`; the markup was
  corrected *and* a defensive `order` rule was added so a future content block
  cannot push the heading down.
- **Print styling.** A dark `color-scheme:dark` UI needs an explicit light
  print override; the previous rule set `color:#000` on a dark `--surface`
  background, producing unreadable output.

## Defects corrected

### Colour and contrast
1. `.feature-index span` — near-white `--ink` on an 88%-white chip → dark `--paper`.
2. `.panel-index span:first-child` — near-white text on bright cyan `--mint` → dark ink.
3. `.filter-chips a.is-active` — `#fff` text on a `--ink` (near-white) pill → dark ink.
4. `.main section section` — nested cards used the same background as the parent;
   given a distinct shade and border so nesting is visible.
5. `errors/friendly.blade.php` — `theme-color` `#171823` matched the main layout's `#0A1028`.
6. `@media print` — replaced with a full light-paper override (white background,
   dark ink, retained verdict border accent, hidden decorative artwork).

### Direction (RTL/LTR)
7. Fifteen Arabic-only page subtitles were bilingualised and their forced
   `dir="rtl"` removed, so text and direction now follow `app()->getLocale()`.
8. `smart/result.blade.php` showed the *opposite* language in its verdict
   subtitle with an inverted `dir` expression; corrected to the active locale.
9. URL, domain, e-mail, password and technical-token fields now use `dir="ltr"`
   plus `lang="en"` and `.ltr-data`; the `tel:192` link no longer forces RTL.
10. Directional `↗` glyphs are wrapped in `.dir-arrow` and mirrored via
    `html[dir=rtl]`; decorative orbits/glows/logo mark mirror too.
11. `qr-comparison` domain lists, decoded URLs and the settings preview's
    English sample are isolated as LTR.

### Order and layout
12. `safety/report.blade.php`: the academic notice preceded the page heading;
    the heading is now first in the DOM and pinned by CSS `order`.
13. Fifteen "legacy" pages (scan, directory, cases, family, message, call,
    legal, report, settings) used unclassed `<div>` wrappers and inherited one
    generic grid. They now share `.legacy-page` with explicit rules for the
    meta strip, heading, cards, form rows, trailing strip and responsive gaps.
14. `.workspace-page` and `.result-workspace` were referenced in markup but had
    no frame rules; both now have explicit grid rhythm.
15. `scan/file.blade.php` numbered safety tips received `.tip-list` / `.tip`
    layout; file/QR picker zones use a consistent `.file-upload` style.

### Broken or empty widgets
16. `scan/history` and `cases/index` rendered empty conditional icon blocks;
    replaced with visible tone-specific `.state-mark` markers.
17. `smart/result.blade.php` had empty icon spans, a duplicate "recommended"
    block and an unclosed wrapper; rebuilt on the existing `.result-workspace`
    pattern used by `x-experience-result`.
18. Four `tel:` links and the directory "source" link had no label at all —
    invisible click targets; now bilingual, visible buttons/links.
19. Three `onchange` handlers referenced element IDs that never existed
    (`selected-file-name` / `-qr-name` / `-email-name`) and threw on every file
    pick. `app.js` already owns filename and size feedback via
    `.file-upload` / `.file-upload__text`, so the dead handlers were removed and
    the QR picker was given those classes. The duplicate `onclick` on the file
    page's button was removed.
20. `__(__( ... ))` double translation wrapping removed from `safety/game`,
    `evaluation/index` and `components/incident-checklist`.
21. Single-language hardcoded copy fixed in `incident-guide`, `safety/settings`
    preview, `safety/report` option labels, `qr-comparison`, and fifteen
    English-only meta badges / footer labels. All existing translation keys
    (1,027 per locale in `lang/{ar,en}.json`) were reused; no language file was
    modified.
22. `layouts/app.blade.php`: the default title rendered "AmanLink · AmanLink";
    now a single "AmanLink" when no section title exists.

## Assumptions

- The dark palette is the intended brand design; it was preserved and corrected,
  not replaced with a light theme. No `prefers-color-scheme` toggle was added
  because that would be a new feature, not a defect fix.
- Translation catalogue keys are authoritative; new strings were introduced
  only where neither language had coverage, using the existing inline
  Arabic/English ternary pattern already used throughout these views.
- `js/vendor/jsQR.js` and `js/vendor/chart.umd.min.js` are present locally;
  no vendor asset, CDN, or remote font was added.

## Limits

- CSS and view-source checks cannot prove visual correctness. No browser
  screenshot comparison, contrast measurement, screen-reader pass, or
  older-browser (``:has()`, `aspect-ratio`) verification was completed here.
- Only the 15 pages with the shared legacy skeleton were restructured. Other
  pages keep their existing class-based layouts; they were checked for the
  specific defects above but not comprehensively redesigned.
- Verdict wording, evidence content, scan behaviour, consent flows, and
  provider availability are untouched. In particular the pre-existing
  reassurance copy inside `smart/result.blade.php` was preserved verbatim.
- These are guidance-UI corrections. They do not change what a check can
  establish, and they make no claim about safety, compromise, or accuracy.
