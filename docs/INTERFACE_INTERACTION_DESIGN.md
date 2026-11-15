# Directory, call assessment, and upload interactions

## Basis and scope

WCAG 2.2 criteria for keyboard access, focus, labels, status messages, and dragging alternatives inform these changes. Published directory records, call assessment inputs, and upload acceptance rules come from application services.

- https://www.w3.org/TR/WCAG22/
- `OFFICIAL_DIRECTORY_DESIGN.md`
- `FRONTEND_BEHAVIOR_CONTRACT.md`

## Decisions

- Render website reporting channels as an explicit open action and a copy action. Give directory cards their own height and group reviewed sources by address.
- Show one question at a time in the call assessment when scripts run. Retain a single native form with all questions visible for keyboard use and fallback. Indicate the current step and let people review their answers before submission.
- Group safety tools by purpose and explain the difference between phone-number lookup and submitting a community report.
- Give upload fields a shared drop area, native picker, selected filename, and removal control. Drops set the real input or follow the existing combined scanner's file flow. Validation remains authoritative on the server. Screenshot extraction still requires its own action.

## Limits

Directory links come from reviewed records and open only when selected. The interface does not check their reachability. Upload previews are transient. Wizard progress reflects answers supplied by the user; verdicts and guidance still come from the application checks.
