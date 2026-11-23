# Flask site restoration — 2026-11-23

The current request explicitly removes domain registration checks, breach checks,
call evaluation and the Defense Lab from the public website. Their old Flask
routes must return 404 for both GET and POST; the engine can retain reusable
internal code. React and Flask remain the only website runtime.

The home action opens one comprehensive form accepting either text/a URL or a
file, with one submit action. Actual local type probes select the existing
scanner. Multiple simultaneous inputs require the user to select one; there is
no invented merged verdict. File inspection remains a separate tool. Reviewed
trusted entities move into a highlighted sticky header link. Awareness becomes
a small, extensible collection of videos, with no practice/scoring or automatic
third-party embeds. Sources: Jordan NCSC's national awareness programme
(https://www.ncsc.jo/AR//NewsDetails/ncsc_launches_the_2026_national_cybersecurity_awareness_campaign),
FTC video catalogue (https://consumer.ftc.gov/media) and phishing guidance
(https://consumer.ftc.gov/articles/how-recognize-avoid-phishing-scams).

Scanning never requires a session identity. Google OIDC uses verified subject,
state, nonce and PKCE; profile/email scope supports a real account and the existing
administrator email policy. Only Google's verified email can match the configured
administrator; neither first registration nor a request parameter grants a role.
No Google tokens are stored. SQLite holds account settings, admin change metadata
and explicitly saved scan metadata, never raw input, file names, QR payloads,
evidence text or response bodies. A short-lived signed metadata receipt is bound
to the authenticated user. Guests get no persisted scan record. History is
filterable/exportable/deletable and account suspension is checked on each request.

Administration restores overview, account controls, provider controls, reviewed
directory editing, public text editing and an audit trail. Provider keys are
encrypted using a key derived from the launcher's persistent protected Flask key,
and never returned to HTML/logs. Controls do not imply provider availability or
permission: external checks still require per-scan consent. No original private
scan content or encrypted feedback is imported. Existing engine tests establish
regressions for controlled inputs, not overall detection accuracy.

Validation: unittest access-control/CSRF/ownership/metadata projection and removal
regressions; React production build; real localhost scanner fixtures; route/link
audit and browser inspection in both languages. No provider check is executed
without consent. Legacy Laravel remains a source archive, not a runtime dependency.
