# Site-wide interface maintenance

## Basis

Follow the product’s existing route and evidence contracts. Use WCAG 2.2 guidance for reflow, visible focus, meaningful link labels, and reading order. Use document direction and logical CSS properties for the Arabic and English layouts.

- WCAG 2.2: https://www.w3.org/TR/WCAG22/
- W3C right-to-left authoring guidance: https://www.w3.org/International/questions/qa-html-dir.en.html
- Product behavior: `FRONTEND_BEHAVIOR_CONTRACT.md` and `AMANLINK_INTERFACE_REDESIGN.md`.

## Decisions

- Replace Laravel’s utility-dependent pagination with local markup. Use one group of controls, bounded icons, localized page labels, and retained filters.
- Give policy sections a readable table of contents and privacy providers individually named links. Keep legal wording and source URLs as supplied by the project.
- Put specialist check inputs and their permission controls ahead of extended help. Use the same page hierarchy for the remaining utility and administrative pages. Keep application route, form, and JavaScript contracts available.
- Keep structured technical data in its natural direction. Use labeled horizontal scrolling when a data table needs its full column structure.

## Limits

The review tests navigation, rendering, and interface behavior using isolated records. Provider accuracy, policies, and the identity of directory contacts require the existing review and verification processes.
