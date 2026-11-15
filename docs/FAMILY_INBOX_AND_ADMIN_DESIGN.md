# Family alerts and administration layout

Family Circle keeps the existing two-party consent and metadata-only alert rule. A saved potential-threat result creates a database notification for each eligible supporter with an accepted connection. Neither a pending invitation nor a caution verdict creates an alert. Notifications report a possible danger and cannot establish that an incident occurred. An invitation stays inside AmanLink.

The header shows an unread count, and a short live-region notice announces new alerts while an eligible user is viewing the site. A same-origin authenticated request checks every three seconds while the tab is visible and refreshes on return. Stop polling while hidden, coalesce requests, and back off after failures. This works with the existing Laravel and SQLite deployment without a separate broadcast service. It delivers updates on the next successful request. It does not send email, OS notifications, or alerts to a closed browser. Keep alert IDs in tab memory only. Render the minimum consented fields and keep the fetch response and inbox private and uncached.

Place the alert inbox before invitations and connections. Use clear sender/recipient roles, visible consent language, native controls, and bidirectional layouts. In administration, separate overview, review tools, integrations, account limits and recent activity. Preserve verification, role gates, audit and secret redaction. Make charts readable as tables and keep their existing refresh behavior.

References: WCAG 2.2 status messages and reflow (4.1.3 and 1.4.10); existing Laravel database notification and family consent flow in `FamilyAlerts.php` and `FamilyController.php`; `docs/SECURITY.md` and `docs/DATA_RIGHTS_DESIGN.md`.
