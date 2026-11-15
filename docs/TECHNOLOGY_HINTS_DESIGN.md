# Consent-based HTTP technology hints

## Research basis

- RFC 9110 §10.2.4 defines the `Server` response field as information about
  software used to handle the response. It is optional and does not attest to
  the origin behind proxies or CDNs: https://www.rfc-editor.org/rfc/rfc9110.html#section-10.2.4
- `X-Powered-By` is a non-standard, self-reported response header:
  https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Powered-By
- The existing redirect observer follows the project's SSRF controls and
  explicit-consent contract in `docs/REDIRECT_ANALYSIS_DESIGN.md`; it reads
  bounded response headers only and never renders or executes a page.

## Feature and assumptions

The separately consented HTTP redirect observation may now extract a small,
allowlisted set of technology names from `Server` and `X-Powered-By` response
headers at each observed hop. It returns only a normalized technology ID and
the header name. Raw header contents and version strings are never returned.
No verdict, risk weight, CVE association, software-vulnerability claim, or
technology inference is added to the ordinary offline link scan.

## What this establishes

It establishes only that a contacted endpoint returned a header whose text
matched a known product signature. Headers can be absent, intentionally
minimized, supplied by an intermediary, stale, or false. A reverse proxy can
conceal the origin technology. Therefore these are unverified clues for
context, not a validated inventory of the website's stack.

## Boundaries and limits

- The existing separate, unchecked consent is still required before contact.
- No additional requests are made beyond the existing initial request and
  bounded redirect chain. Public-address validation, pinned sockets, verified
  TLS, time and header limits, secret-free worker environment, and no-body-read
  behavior remain unchanged.
- Only `Server` and `X-Powered-By` are inspected. No HTML, JavaScript, cookies,
  DNS enumeration, certificate-transparency search, subdomain discovery,
  active vulnerability test, or third-party OSINT provider is added.
- Unknown, missing, malformed, or non-matching headers produce no technology
  hint; they do not imply that the site uses no identifiable technology.
- This bounded observation is not an integration with a separate product named
  InfoHunter. Such integration requires the exact authorized project/API and
  data-flow documentation.

## Verification

Use synthetic HTTP headers and patched sockets only. Tests must verify that
recognized product IDs are normalized, versions and raw values are omitted,
unrecognized headers create no hint, no response-body bytes are read, and the
Laravel bridge rejects unknown IDs or arbitrary values.
