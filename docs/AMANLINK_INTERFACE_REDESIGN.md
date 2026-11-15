# AmanLink interface redesign

## Direction

The public homepage leads with what a person can check, then shows a clearly marked example of a suspicious text and the next action. The directory gives each published organization a card with contacts, sources and review dates. The account puts personal details and common destinations ahead of history and preferences. Saved reports and scam practice have distinct page headings and actions.

Warm off-white is the page background, forest green marks primary actions, and light peach, yellow and mint support the content. The shared stylesheet owns the palette and controls. New page layouts replace their previous Blade markup and CSS rules.

## Basis and references

- WCAG 2.2 informs contrast, keyboard focus, reflow and target size. https://www.w3.org/TR/WCAG22/
- W3C internationalization guidance informs HTML direction, logical CSS properties and the isolation of mixed-script data. https://www.w3.org/International/questions/qa-html-dir.en.html
- The project behavior contract and directory design define guest access, authentication, scan evidence, publication review and source handling. See FRONTEND_BEHAVIOR_CONTRACT.md and OFFICIAL_DIRECTORY_DESIGN.md.

## Assumptions and limits

- “Three official centres” refers to the directory entries the owner saw. The existing published data determines the number of cards. Filtering and pagination remain available.
- The homepage example teaches a recognizable pressure tactic. It contains no live URL and makes no claim that a scan was run. The practice game continues to label its examples as fictional.
- Directory review dates indicate recorded source review. They cannot establish the identity of a caller or whether a message is authentic.
- The work covers the pages named in the request and the shared shell and palette. Screens outside those layouts inherit shared styling. Scan engines, permissions, persistence and external consent follow the existing behavior.
