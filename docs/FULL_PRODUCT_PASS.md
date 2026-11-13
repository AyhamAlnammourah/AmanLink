# Full product pass — design basis and QA

## Before-design critique (2026-11-13)
Actual Playwright/Edge screenshots: qa-screenshots/before/{home,scan,result,call,family,directory,about,footer}-{ar,en}-{375,768,1280}.png. Synthetic account, isolated database/private engine, browser third-party requests blocked. No real user inputs/providers used.

- Home: the universal form precedes the identity/hero, consuming the first mobile screen. Long English editorial headings inside RTL interrupt reading; decorative radar competes with the real action. Several CTAs tell different stories.
- Scan: an auto-detect form, toolkit search, message-lab promotion and seven cards compete at the same level. Users cannot distinguish the preferred path from specialist alternatives.
- Results: useful evidence exists, but hierarchy and repeated panels obscure the immediate action. Simple/details selection needs to be contextual, not first-login onboarding.
- Call: all question groups are presented together; tight checkbox rows, contradictory answers and banking lookup increase cognitive load for a stressed reader.
- Family: asymmetric invitation mechanics are explained in long English paragraphs. Help-seeker/supporter roles and incoming/outgoing statuses lack separate visual hierarchy.
- Directory: verification data is valuable, but sources/phones/domains compete in undifferentiated blocks; category selection and search need to lead.
- About/information: generic policy template applies a legal-draft banner even to About/FAQ. Missing operator identity must remain honestly empty/hidden; legal approval must never be invented.
- Footer: a flat wrapping eight-link list lacks grouping and predictable scanning. Global navigation has the same information-priority problem.

## Design decisions
Neutral canvas, charcoal text, deep-green action color, semantic risk colors; one inline SVG system. IBM Plex Sans Arabic with matching IBM Plex Sans, self-hosted OFL, font-display swap. Tokens define type/spacing/radius/motion. Max 1160px content and 70ch reading measure. Mobile-first logical CSS, 44px targets, explicit focus, prefers-reduced-motion. Home leads with one Scan now action; specialist tools secondary. Result order: verdict, why, next action, collapsed details. Different components for directory rows, questionnaire steps, family relationships and saved reports.

Research: PHP configuration/scan-dir inheritance https://www.php.net/manual/en/configuration.file.php ; IBM official typeface/OFL https://www.ibm.com/design/language/typography/typeface/ ; existing project privacy/consent and rule-based evidence requirements. This redesign does not establish scanner accuracy, sender identity, regulatory approval or complete accessibility conformance.

## Execution and verification
Follow approved P0-1..P2-5 order, small commits. Keep old routes and core scanning contracts; additive content/team models only. Isolated QA accounts and database only; no destructive operations on actual user data. Operational words pending/draft in a real workflow are retained; developer placeholder banners are removed without false review claims. Team/identity remain empty and hidden until supplied.

Screenshots before/after at 375/768/1280 in both languages; inspect hierarchy, spacing, alignment, consistency, typography, color, mobile and professional appearance. A score below four requires repair/re-capture; scores are human assessment, not an accuracy claim. Automated checks cover overflow, console errors, focus, reduced-motion and contrast. Functional tests use harmless fixtures and real local engine rules; mocked transports only in unit tests. Provider outages stay explicit, never replace them with invented results.
