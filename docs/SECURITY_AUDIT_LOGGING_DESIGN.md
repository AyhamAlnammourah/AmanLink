# Structured security audit logging

## Research basis

- Laravel 11 routes named channels through Monolog and supports daily rotation, retention, and custom formatters ([Laravel logging documentation](https://laravel.com/docs/11.x/logging)).
- Python's standard logging facility supports application-defined structured output and formatters ([Python logging documentation](https://docs.python.org/3/library/logging.html)).

## Design and assumptions

Laravel writes allowlisted security events as JSON to a dedicated daily file retained for 30 days. Python engine failures use the same core event fields and carry the Laravel request UUID through `X-Request-ID`. Event fields include timestamp, event type, severity, request ID, account ID when known, categorical metadata, exception class, and a keyed IP fingerprint. The Laravel fingerprint uses `APP_KEY`; the engine uses its configured shared secret. Neither key is written to logs. Raw scan content, URLs, uploaded-file data, OAuth payloads, provider credentials, and exception messages are excluded.

The IP fingerprint is pseudonymous personal data and remains linkable within each service for the life of the key and the log retention window. Its purpose is security-event correlation, not user profiling. Access to runtime logs must remain restricted to platform operators. Laravel's daily handler removes files older than 30 days when it rotates logs; operators must ensure the logger runs regularly and configure any external log collector to the same retention limit.

## What this establishes and limits

These logs support incident triage and request correlation across the web application and engine. They do not constitute tamper-proof evidence, a SIEM, centralized alerting, or a guarantee of log delivery. The engine records application failures; Uvicorn access logging remains disabled to avoid logging request URLs or inputs. Account identifiers are omitted when no authenticated actor exists. In console contexts where a signing key or client IP is unavailable, the IP fingerprint is null.

## Verification

Automated tests assert JSON fields, request ID propagation, IP pseudonymization, and omission of raw URL/input markers in Laravel and engine logging.
