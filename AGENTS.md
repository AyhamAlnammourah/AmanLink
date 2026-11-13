# AmanLink project rules

These rules apply to the entire repository and to every task performed in it.

AmanLink consists of a Laravel 11 web application in `laravel/`, a Python FastAPI scanning engine in `engine/`, and SQLite persistence.

## 1. Authentic results

- Never use fake, mock, random, or hard-coded scan results in scanners or the user interface.
- Every reported signal and verdict must be supported by evidence from checks actually performed.
- When a provider or lookup is unavailable, return an explicit `inconclusive` or `unavailable` status. Never invent a verdict or treat a missing response as a successful check.
- Track check availability separately from the verdict vocabulary defined below.

## 2. Privacy and consent

- Never persist raw messages, files, emails, screenshots, or QR URLs.
- Persist scan metadata only. This restriction also applies to logs, caches, reports, and other persistent storage.
- Explicit exception authorized by the 2026-11-13 Evaluation Lab request: a user may separately opt in to storing their SMS/message text or link text as an encrypted feedback sample. Access/export expires after 30 days; clear expired ciphertext through scheduled cleanup and review-page access, and disclose the scheduler dependency. Never infer this consent from submitting a scan or feedback alone. Require permission/no-sensitive-data acknowledgment, record consent, support withdrawal, and restrict review/export. Files, emails, screenshots and standalone QR payloads remain excluded. Reports/logs/caches/Graphify must never contain these raw samples; normal scan persistence stays metadata-only.
- Use external APIs, including VirusTotal, Google Safe Browsing, Gemini, and HIBP, only with explicit user consent for the relevant external check.

## 3. Secrets and security

- Never log or display secrets.
- Do not modify `.env`, `APP_KEY`, or `ENGINE_API_SECRET`.
- Never disable TLS certificate verification or OAuth state checks.

## 4. Timezone and languages

- The project timezone is `Asia/Amman`.
- Every user-facing text must be available in Arabic and English.
- Arabic interfaces must use RTL layout. English interfaces must use LTR layout.
- Apply the same language requirements to validation messages, errors, evidence explanations, and unavailable or inconclusive states.

## 5. Tests

- Every change requires tests using PHPUnit for Laravel and/or Python `unittest` for the engine, as appropriate to the change.
- Keep all existing tests green.
- Run the relevant tests and report the commands and outcomes. Explicitly report any tests that could not be run and why.

## 6. Reusable scan architecture

- Keep Laravel scan business logic in service classes and Python scan logic in engine core modules.
- The website and a future `/api/v1` must reuse the same scanning implementation.
- Keep controllers focused on request orchestration and response handling.
- Do not place business logic in Blade templates.

## 7. Verdicts and evidence

- The only permitted verdict values are `potential_threat`, `use_caution`, and `no_warning`.
- Each verdict must include an evidence list. Each evidence item must contain the signal, an explanation in Arabic and English, and its source.
- Make incomplete checks and unavailable providers explicit. Do not fabricate evidence to fill an evidence list.
- Present results as guidance, not guarantees of safety or compromise.
- The system is rule-based, not a trained classifier. Never describe it as a trained classifier or make claims that imply otherwise.

## 8. Feature design notes

- Before adding a feature, write a short design note in `docs/`.
- State the feature's research basis, supporting references, assumptions, and limits.
- Describe what its checks can establish and where results may remain inconclusive.

## 9. Task completion report

At the end of every task, include all four of the following:

- Summary.
- Changed files.
- How to test, including tests run and their outcomes.
- Known limitations.

## 10. Project memory (Graphify)

- Before resuming work, query the existing Graphify graph and read the relevant entry in `docs/WORK_LOG.md`; verify only details that may have changed.
- At the end of each task, update `docs/WORK_LOG.md` with completed work, tests, remaining work, and relevant paths. Run `graphify update . --no-cluster` to refresh the local code graph without an LLM, then query the changed feature to verify it is indexed.
- Never index `.env`, private data, databases, storage, runtime logs, dependency trees or uploaded inputs. Do not use remote/LLM indexing services without explicit consent. Record indexing failures honestly; a work log is not a substitute for an actual Graphify graph.
