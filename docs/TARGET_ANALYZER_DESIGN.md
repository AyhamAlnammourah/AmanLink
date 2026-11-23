# All-in-One Target Analyzer

One guest-accessible form at `/scan/link`, named Link Scan, accepts an HTTP(S) URL, a domain
name, or a single IPv4/IPv6 address. Local parsing uses Python `ipaddress`,
Unicode UTS #46 hostname normalization, the bundled public suffix list, and
the existing URL evidence rules. Literal IP scope is an observation, with no
safety verdict. Public DNS and registration checks use the extracted hostname
and registered domain respectively. Registration uses the existing IANA RDAP
bootstrap and restricted authoritative WHOIS fallback, based on RFC 9083.

The form separates permissions for DNS/registration, HTTP observation, and
provider reputation. Network inputs are limited to the disclosed data. HTTP
observation uses the existing isolated worker, validates every destination,
pins the public IP, and verifies TLS. It reads bounded response headers and
certificate details on standard web ports, up to five redirects in five
seconds. Standard HTTP redirects and unambiguous Refresh or HTML meta refresh
directives are followed. HTML inspection is inert and limited to the first
8 KiB of an uncompressed HTML response. Scripts and page resources are never
executed or loaded by a browser. No raw headers such
as Set-Cookie or authorization material are returned. Result URLs omit query
and fragment text. Existing legacy redirect behavior is preserved.

DNS records and independently authorized modules run concurrently. A/AAAA
records seed up to four deduplicated IP observations; PTR uses the configured
resolver and public IP enrichment uses a read-only VirusTotal record. Vendor
counts and country/ASN descriptions are provider observations, not normalized
abuse scores, verified ISP ownership or precise location. Open-port probes
and service enumeration are outside this public tool. Non-global addresses
receive local facts only. Measured status and elapsed time are returned per
check; missing data remains explicit. A machine-wide gate bounds concurrent
network bundles. Provider responses, DNS and redirects have finite limits.

The standalone link and redirect screens are retired. Old `/tools/target`
page links lead to `/scan/link`, and old target POSTs still use the same handler.
Redirect tracing remains an optional part of the unified report. Signed-in users
can explicitly save URL and domain result metadata using the existing history flow.

Flask HTML and JSON share an engine result at `/scan/target`. POST to `/scan/link` with
`Accept: application/json` for JSON from Flask, and obtain a CSRF token from
the same browser session first. No raw input is stored in history, logs, or
the registration cache. Sources: [Python ipaddress](https://docs.python.org/3/library/ipaddress.html),
[UTS #46](https://unicode.org/reports/tr46/), [RFC 9083](https://www.rfc-editor.org/rfc/rfc9083.html),
[VirusTotal domains](https://docs.virustotal.com/reference/domains-object) and
[VirusTotal IP addresses](https://docs.virustotal.com/reference/ip-object).

## Result presentation and evidence — 2026-11-23

Use the AmanLink reference image for the verdict card, ordered route and coverage
cards. The hero distinguishes local-only analysis, completed exact-URL reputation,
and no available verdict. A provider warning affects the headline only when that
check completed for the submitted URL. Domain/IP vendor reports stay attributed
context. A certificate verification failure is a caution supported by the connection
attempt. These are evidence rules; no detection accuracy percentage is claimed.

The route shows the normalized submission and observed HTTP hops without query
values. A hop's IP comes from the pinned socket that produced its HTTP response.
Independent DNS resolutions are labeled separately. Country appears only if a
provider returned a country for that exact IP. Vendor counts use validated response
fields and the denominator excludes timeouts. No new outbound requests are made
to fill gaps in the report. Validation covers pending providers, positive reports,
partial traces, IP-only reports, and the responsive Arabic/English interface.
