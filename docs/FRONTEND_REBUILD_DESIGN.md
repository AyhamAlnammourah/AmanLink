# Frontend rebuild design note

## Basis

The interface is rebuilt around the supplied AmanLink brand board: midnight navy `#0A1028`, electric blue `#0E5BFF`, cyan `#00D1FF`, and white `#F7FAFF`. Semantic result states keep distinct text and shapes; red is reserved for danger, amber for caution, green for no warning, and gray for inconclusive results. A responsive page hierarchy gives the public landing page a clear introduction and sign-in path. Scan tools appear only after authentication, in their own workspace. The visual language is implemented with existing Blade templates and plain CSS.

## Research and supporting references

- WCAG contrast, keyboard access, reflow, and focus requirements are documented in the existing `docs/AUDIT.md` and the repository accessibility policy pages.
- The application behavior and privacy constraints are documented in `docs/SECURITY.md`, `docs/UNIVERSAL_SCAN.md`, and `docs/FRONTEND_BEHAVIOR_CONTRACT.md`.
- Existing routes and controllers remain the source of truth for authentication, consent, scan behavior, and available evidence.

## Assumptions

- Scanner routes remain behind the existing authentication middleware. The public landing page should invite sign-in without exposing the scanner's upload form.
- The scan workspace is the authenticated entry point for specialist checks. The unified scan entry remains available there as a secondary path.
- No local font files are present in the repository. System UI fonts are used without a CDN until licensed, brand-selected font files are available.
- Existing copy about checks and privacy is retained only where it accurately describes implemented behavior; the new landing copy avoids invented metrics and guarantees.

## Limits

- This task changes presentation and front-end templates only. It does not change authentication or scanner implementation.
- System UI glyphs can differ across operating systems. Formal screen-reader and accessibility conformance audits remain separate work.
- Visual acceptance still needs a browser review at phone, tablet, and desktop widths; automated screenshot capture is unavailable in the current environment.
