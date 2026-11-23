# AmanLink Flask implementation map

Start here when resuming with a smaller model. Read the latest Flask entries in `docs/WORK_LOG.md`, then use Graphify on the symbols below and open only the files for the current step. Earlier migration notes are historical. This map records code inspected on 2026-11-22. It does not represent a new deployment.

## Runtime and ownership

```text
Browser → ngrok (optional) → Waitress :8080 → Flask → private FastAPI :8000
                              React + Jinja         engine/core scanners
```

| Layer | Start here | Owns |
|---|---|---|
| Startup | `start.ps1`, `start-flask.ps1` | Service startup, readiness and tunnel |
| Web | `flask_web/__init__.py`, `templates/` | Routes, session locale and CSRF, input validation, response presentation |
| React | `flask_web/frontend/app.jsx`, `screens.jsx`, `navigation.mjs`, `studio.*.json` | Home, catalog component, navigation, filtering and translations |
| Build | `flask_web/vite.config.js`, `static/build/` | Bundle served by Flask. Rebuild from `flask_web` |
| Engine | `engine/main.py`, `engine/core/request_security.py`, `engine/core/resource_limits.py` | Private authenticated API, bounded checks, upload admission, actual verdicts and evidence |
| Migration reference | `laravel/routes/web.php`, `app/Services/Scan/` and `app/Services/DetectionRegistry.php` under `laravel/` | Previous behavior and acceptance criteria. PHP is outside the Flask runtime |

The requested direction is Laravel → Flask. Public scans are account-free. Keep existing scan engines and explicit provider-specific permission. Never persist raw scan input. Show unavailable checks separately from verdicts. Preserve Arabic/RTL and English/LTR, and keep live untrusted browser execution disabled until isolation is qualified.

## Implementation order and definitions of done

1. **Fix Tools navigation first.** Confirmed by source: Flask has no `GET /tools`, the React nav points at `/#explore`, and `Catalog` reads `context.account[0].url` even though Flask supplies an empty account array. Add a real Flask catalog route with searchable React cards and a usable server-rendered list. Route the header and all-tools CTA there. Check direct load, refresh, back/forward, filters, opening cards and locale on the local and public site.
2. **Unify page and form behavior.** React's `readPage` falls back from `#main` to the whole body when a destination lacks the page wrapper. Its submit interception currently ignores the submit button's `formaction` and passes responses through an HTML parser. Inspect these paths with the existing image scrub button and a safe fixture. Use a common Flask shell and real route-specific forms, preserve native download submission, and keep errors and retry actions inside the active tool. Ensure GET refresh never repeats a scan and POST failures never fall back to the link form. Test language change from a tool page.
3. **Audit every visible tool with a route and a result.** Read Flask's `SCAN_TOOLS` and React's tool context as the starting inventory. Verify link, message, file, QR, domain, email, breach, Universal text/file, image inspect/download, call assessment, redirects, lab and directory. Use controlled local fixtures for submissions. Check route, form labels and status, engine destination, evidence or explicit incomplete status, and next action. Separately verify that unconsented provider requests do not leave the engine. Compare with Laravel's corresponding service only for behavior actually missing. Clarify ambiguous user terms after the baseline audit if the affected screens remain unidentified.
4. **Complete permanent features as separate, testable slices.** Port Universal Scan review/override and mixed input behavior using the existing engine probes. Keep normal/expert views on one result. Compare controlled sandbox, recorded replay, Ghost Identity, protection and hypothetical reasoning against existing labeled engine outputs. Local AI has a research artifact but prior inspection found no approved active model. Reuse engine training/evaluation and define a private operator workflow for Self-Healing with verified labels, quality gates, explicit approval, immutable versions and rollback. Do not expose model governance through the anonymous site. Use the existing cross-process gate rather than taking it a second time inside an already gated upload.
5. **Ship only after exercising the changed path.** Run `engine/venv/Scripts/python.exe -m unittest discover -s flask_web/tests -v` from the root and `npm run build` from `flask_web` after React edits. Run the affected engine unittest modules from `engine/` when changing scanner integration. Refresh only the verified Flask process via the established launcher, then verify the actual public route and representative submissions. A homepage 200 or a passing Flask test client is insufficient evidence for browser behavior.

Update the work log with verified results and use local Graphify refresh. Keep unresolved items explicit. Do not re-read the full Laravel route inventory unless the current slice depends on it.
