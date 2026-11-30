"""Concurrent, consented inspection of a single target. No input persistence."""
import asyncio
from dataclasses import dataclass
import ipaddress
import re
import time
from urllib.parse import unquote_plus, urlsplit, urlunsplit

import dns.asyncresolver
import dns.exception
import dns.reversename
import idna

from core.attack_reasoning import reason_from_evidence
from core.link_scanner import scan_link
from core.public_http import is_public
from core.redirect_analysis import isolated_redirects
from core.registration_lookup import LookupUnavailable, RegistrationLookup, normalize_domain
from core.resource_limits import MachineGate, ResourceUnavailable
from external.target_reputation import lookup_record
from external.url_reputation import check_safe_browsing, check_virustotal_url


DNS_TYPES = ('A', 'AAAA', 'MX', 'TXT', 'NS', 'CNAME')
DNS_TIMEOUT = 3
PROVIDER_TIMEOUT = 12
REGISTRATION_BUDGET = 10
MAX_IPS = 4
REGISTRATION = RegistrationLookup(cache_domains=False)
NUMERIC_HOST_END = re.compile(r'(?:[0-9]+|0x[0-9a-f]*)\Z', re.I)
NON_PUBLIC_SUFFIXES = ('localhost', 'local', 'test', 'invalid', 'example', 'internal', 'onion', 'home.arpa', 'in-addr.arpa', 'ip6.arpa')
REDIRECT_FIELDS = {'redirect', 'redirect_uri', 'next', 'return', 'return_to', 'return_url', 'continue', 'destination'}
CREDENTIAL_FIELDS = {'password', 'passwd', 'token', 'access_token', 'api_key', 'otp', 'key', 'secret'}


@dataclass(frozen=True)
class Target:
    kind: str
    host: str
    scheme: str | None = None
    port: int | None = None
    url: str | None = None
    public_url: str | None = None
    inferred_scheme: bool = False
    parameters: int = 0
    credentials_present: bool = False
    address: str | None = None
    registered_domain: str | None = None


def parse_ip(value):
    if '%' in value:
        return None
    try:
        return ipaddress.ip_address(value)
    except ValueError:
        return None


def parse_target(raw):
    value = raw.strip()
    if not 1 <= len(value) <= 2000 or any(ch.isspace() or not ch.isprintable() for ch in value) or '\\' in value:
        raise ValueError('invalid_target')
    literal = value[1:-1] if value.startswith('[') and value.endswith(']') else value
    ip = parse_ip(literal)
    if ip and (literal == value or ip.version == 6):
        return Target('ipv4' if ip.version == 4 else 'ipv6', str(ip), address=str(ip))
    if '://' in value and not value.lower().startswith(('http://', 'https://')):
        raise ValueError('invalid_target')
    explicit = value.lower().startswith(('http://', 'https://'))
    if value.startswith('//'):
        raise ValueError('invalid_target')
    parts = urlsplit(value if explicit else 'https://' + value)
    host_raw = parts.hostname or ''
    port = parts.port
    authority = parts.netloc.rsplit('@', 1)[-1]
    if (not host_raw or port == 0 or '%' in host_raw or (authority.endswith(':') and port is None)
            or ('[' in authority and not re.fullmatch(r'\[[^\]]+\](?::[0-9]+)?', authority))):
        raise ValueError('invalid_target')
    address = parse_ip(host_raw)
    if address:
        host = str(address)
        registered = None
    else:
        host = idna.encode(host_raw, uts46=True, transitional=False).decode('ascii').lower().removesuffix('.')
        if '.' not in host or NUMERIC_HOST_END.fullmatch(host.rsplit('.', 1)[-1]):
            raise ValueError('invalid_target')
        try:
            _, registered = normalize_domain(host)
        except ValueError:
            registered = None
    credentials = '@' in parts.netloc
    if not explicit and credentials:
        raise ValueError('invalid_target')
    if address and not explicit and '/' in value and re.fullmatch(r'\d+', parts.path[1:]):
        raise ValueError('invalid_target')  # A CIDR network is not a single address.
    is_url = explicit or port is not None or any(mark in value for mark in '/?#')
    if not is_url:
        if address or '[' in value or ']' in value:
            raise ValueError('invalid_target')
        return Target('domain', host, url=value, registered_domain=registered)
    authority = f'[{host}]' if address and address.version == 6 else host
    if port is not None:
        authority += f':{port}'
    normalized = urlunsplit((parts.scheme.lower(), authority, parts.path, parts.query, ''))
    return Target('url', host, parts.scheme.lower(), port, value,
                  normalized if not credentials else None, not explicit,
                  parts.query.count('&') + 1 if parts.query else 0, credentials,
                  str(address) if address else None, registered)


def supports_public_checks(target):
    return (not target.credentials_present
            and not any(target.host == suffix or target.host.endswith('.' + suffix) for suffix in NON_PUBLIC_SUFFIXES)
            and bool(target.registered_domain or (target.address and is_public(target.address))))


def browser_destination(raw):
    try:
        target = parse_target(raw)
    except ValueError:
        return None
    if not supports_public_checks(target):
        return None
    if target.kind == 'domain':
        return 'https://' + target.host + '/'
    if target.public_url:
        # The fragment belongs to the browser and is excluded from HTTP scans.
        _, separator, fragment = target.url.partition('#')
        return target.public_url + separator + fragment
    return None


def ip_facts(value):
    ip = ipaddress.ip_address(value)
    endpoint = getattr(ip, 'ipv4_mapped', None) or ip
    if endpoint.is_unspecified:
        scope = 'unspecified'
    elif endpoint.is_loopback:
        scope = 'loopback'
    elif endpoint.is_link_local:
        scope = 'link_local'
    elif endpoint.is_multicast:
        scope = 'multicast'
    else:
        scope = 'public_scope' if is_public(value) else 'special_use'
    return {'address': str(ip), 'version': ip.version, 'scope': scope}


def module(status, **facts):
    return {'status': status, **facts}


async def measured(operation, timeout=None):
    start = time.monotonic()
    try:
        result = await (asyncio.wait_for(operation, timeout) if timeout else operation)
    except TimeoutError:
        result = module('unavailable', reason='timeout')
    except Exception:
        result = module('unavailable', reason='lookup_failed')
    return {**result, 'elapsed_ms': round((time.monotonic() - start) * 1000)}


async def dns_record(host, kind):
    try:
        answer = await dns.asyncresolver.resolve(host, kind, lifetime=DNS_TIMEOUT, search=False)
    except (dns.asyncresolver.NXDOMAIN, dns.asyncresolver.NoAnswer):
        return module('not_found', records=[])
    except dns.exception.DNSException:
        return module('unavailable', records=[])
    records = [row.to_text()[:512] for row in list(answer)[:12]]
    return module('completed', records=records, ttl=answer.rrset.ttl, limited=len(answer) > 12)


async def dns_report(host):
    reports = dict(zip(DNS_TYPES, await asyncio.gather(*(measured(dns_record(host, kind)) for kind in DNS_TYPES))))
    observed = sum(row['status'] in {'completed', 'not_found'} for row in reports.values())
    return module('completed' if observed == len(DNS_TYPES) else 'partial' if observed else 'unavailable',
                  source='DNS', records=reports)


def registration(domain):
    try:
        record = REGISTRATION.lookup(domain, budget=REGISTRATION_BUDGET)
    except LookupUnavailable as error:
        return module('unavailable', reason=error.reason)
    fields = ('registered_domain', 'registrar', 'creation_date', 'expiration_date', 'lookup_method', 'source')
    return module('completed', **{key: record.get(key) for key in fields})


async def url_reputation(url):
    async def lookup(provider, name):
        findings = await provider(url)
        report = module(findings.coverage['status'], source=name, findings=[
            {'severity': item.severity.value, 'source': name} for item in findings if findings.coverage['completed']])
        if 'vendor_counts' in findings.coverage:
            report['vendor_counts'] = findings.coverage['vendor_counts']
        return report
    providers = dict(zip(('safe_browsing', 'virustotal'), await asyncio.gather(
        measured(lookup(check_safe_browsing, 'Google Safe Browsing'), PROVIDER_TIMEOUT),
        measured(lookup(check_virustotal_url, 'VirusTotal'), PROVIDER_TIMEOUT))))
    reports = sum(row['status'] in {'reported', 'completed'} for row in providers.values())
    return module('completed' if reports == len(providers) else 'partial' if reports else 'unavailable', providers=providers)


async def inspect_ip(value, dns_consent, reputation_consent):
    facts = ip_facts(value)
    public = is_public(value)
    ptr, reputation = await asyncio.gather(
        measured(dns_record(dns.reversename.from_address(value).to_text(), 'PTR')) if dns_consent and public
        else asyncio.sleep(0, result=module('not_requested' if public else 'not_applicable')),
        measured(lookup_record('ip_addresses', value, True), PROVIDER_TIMEOUT) if reputation_consent and public
        else asyncio.sleep(0, result=module('not_requested' if public else 'not_applicable')),
    )
    return {**facts, 'reverse_dns': ptr, 'reputation': reputation}


def local_report(target):
    if target.kind in {'ipv4', 'ipv6'}:
        facts = ip_facts(target.address)
        return module('not_applicable', verdict=None, evidence=[{
            'signal': 'ip_address_scope', 'source': 'Python ipaddress',
            'explanation': {'en': f'The input is a valid IPv{facts["version"]} address. Address scope alone does not establish safety.',
                            'ar': f'المدخل عنوان IPv{facts["version"]} صالح. نطاق استخدام العنوان وحده لا يحدد سلامته.'},
        }])
    result = scan_link(target.url)
    available = result['details'].get('verdict_available') is not False
    evidence = [{key: item[key] for key in ('signal', 'explanation', 'source')}
                for item in result['evidence']]
    if target.kind == 'url' and target.parameters:
        query = urlsplit(target.url if not target.inferred_scheme else 'https://' + target.url).query
        names = {unquote_plus(part.split('=', 1)[0]).strip().lower() for part in query.split('&')}
        patterns = (
            (REDIRECT_FIELDS, 'redirect_parameter_name', 'The query includes a field commonly used for redirects. Its behavior was not tested.',
             'يتضمن الاستعلام اسم حقل يُستخدم عادة للتحويل. لم يُختبر سلوكه.'),
            (CREDENTIAL_FIELDS, 'sensitive_parameter_name', 'The query includes a field commonly used for sensitive values. Its value is omitted from the report.',
             'يتضمن الاستعلام اسم حقل يُستخدم عادة لقيم حساسة. لم تُعرض قيمته في التقرير.'),
        )
        for matching, signal, en, ar in patterns:
            if names & matching:
                evidence.append({'signal': signal, 'explanation': {'en': en, 'ar': ar}, 'source': 'Local query structure'})
    return module('completed' if available else 'inconclusive',
                  verdict=result['threat_level'] if available else None, evidence=evidence,
                  summary={'en': result['summary'], 'ar': result['summary_ar']})


def finish_target(result):
    local = result['url_analysis']
    verdict = local['verdict']
    evidence = list(local['evidence'])
    coverage = ['local'] if local['status'] == 'completed' else []
    ranks = {'no_warning': 0, 'use_caution': 1, 'potential_threat': 2}
    for provider in local['reputation'].get('providers', {}).values():
        if provider.get('status') not in {'reported', 'completed'}:
            continue
        findings = [item['severity'] for item in provider.get('findings', []) if item.get('severity') in ranks]
        if not findings:
            continue
        coverage.append('url_reputation')
        answer = max(findings, key=ranks.get)
        if ranks[answer] > ranks.get(verdict, -1):
            verdict = answer
        wording = {
            'potential_threat': ('The provider reported a potential threat for the submitted URL.',
                                 'أبلغ المزوّد عن تهديد محتمل مرتبط بالرابط المُدخل.'),
            'use_caution': ('The provider reported a suspicious signal for the submitted URL.',
                            'أبلغ المزوّد عن مؤشر مريب مرتبط بالرابط المُدخل.'),
            'no_warning': ('The provider returned no warning for the submitted URL.',
                           'لم يُرجع المزوّد تحذيرًا مرتبطًا بالرابط المُدخل.'),
        }[answer]
        evidence.append({'signal': 'url_reputation_' + answer, 'source': provider['source'],
                         'explanation': {'en': wording[0], 'ar': wording[1]}})
    if result['redirect_chain'].get('reason') == 'certificate_verification_failed':
        if ranks.get(verdict, -1) < ranks['use_caution']:
            verdict = 'use_caution'
        coverage.append('connection')
        evidence.append({'signal': 'tls_verification_failed', 'source': 'TLS', 'explanation': {
            'en': 'Certificate verification failed during an observed connection. It does not establish phishing.',
            'ar': 'تعذّر التحقق من الشهادة أثناء الاتصال المرصود. هذا لا يثبت التصيّد.'}})
    result['assessment'] = {'verdict': verdict, 'evidence': evidence, 'coverage': list(dict.fromkeys(coverage))}
    result.setdefault('details', {})['reasoning'] = reason_from_evidence(evidence)
    return result


async def analyze_target(raw, *, dns_consent=False, http_consent=False, reputation_consent=False,
                         url_reputation_consent=False, progress=None):
    target = parse_target(raw)
    domain = target.registered_domain
    address = target.address
    safe_for_network = supports_public_checks(target)
    observation_url = (target.public_url or ('https://' + target.host + '/' if target.kind == 'domain' else None))
    local = local_report(target)
    display_url = None
    if target.public_url:
        parts = urlsplit(target.public_url)
        display_url = urlunsplit((parts.scheme, parts.netloc, parts.path, '', ''))
    result = {'input_type': target.kind, 'target': {'host': target.host, 'registered_domain': domain,
              'display_url': display_url,
              'scheme': target.scheme, 'scheme_inferred': target.inferred_scheme, 'port': target.port,
              'query_parameters': target.parameters, 'credentials_present': target.credentials_present},
              'url_analysis': {**local, 'reputation': module('not_requested' if target.kind == 'url' and safe_for_network else 'not_applicable')},
              'redirect_chain': module('not_requested' if observation_url and safe_for_network else 'not_applicable', hops=[]),
              'domain_info': {name: module('not_requested' if domain and safe_for_network else 'not_applicable')
                              for name in ('dns', 'registration', 'reputation')},
              'ip_info': module('completed' if address else 'not_requested' if domain else 'not_applicable',
                                addresses=[], limited=False, open_ports=module('not_supported'))}
    if address:
        result['ip_info']['addresses'] = [await inspect_ip(address, False, False)]
    if progress is not None:
        progress('local_completed')
    check_url_reputation = target.kind == 'url' and (reputation_consent or url_reputation_consent)
    if not safe_for_network or not (dns_consent or http_consent or reputation_consent or check_url_reputation):
        return finish_target(result)
    jobs = {}
    try:
        with MachineGate():
            if progress is not None:
                progress('external_started')
            if domain and dns_consent:
                jobs['dns'] = asyncio.create_task(measured(dns_report(target.host)))
                jobs['registration'] = asyncio.create_task(measured(asyncio.to_thread(registration, domain)))
            if observation_url and http_consent:
                jobs['redirect'] = asyncio.create_task(measured(asyncio.to_thread(
                    isolated_redirects, observation_url, True, include_details=True)))
            if domain and reputation_consent:
                jobs['domain_reputation'] = asyncio.create_task(measured(lookup_record('domains', target.host, True), PROVIDER_TIMEOUT))
            if check_url_reputation:
                jobs['url_reputation'] = asyncio.create_task(measured(url_reputation(target.public_url), PROVIDER_TIMEOUT + 1))
            if address or 'dns' in jobs:
                async def address_reports():
                    dns_records = {} if address else (await jobs['dns']).get('records', {})
                    resolved = [address] if address else [str(ip) for kind in ('A', 'AAAA')
                        for item in dns_records.get(kind, {}).get('records', []) if (ip := parse_ip(item)) is not None]
                    values = list(dict.fromkeys(resolved))
                    rows = await asyncio.gather(*(inspect_ip(value, dns_consent, reputation_consent) for value in values[:MAX_IPS]))
                    return module('completed' if rows else 'inconclusive', addresses=rows, limited=len(values) > MAX_IPS,
                                  open_ports=module('not_supported'))
                jobs['ips'] = asyncio.create_task(measured(address_reports()))
            completed = dict(zip(jobs, await asyncio.gather(*jobs.values())))
    except ResourceUnavailable as error:
        blocked = module('unavailable', reason=error.code)
        if dns_consent and domain:
            result['domain_info'].update(dns=blocked, registration=blocked)
            result['ip_info']['status'] = 'unavailable'
        if reputation_consent and domain:
            result['domain_info']['reputation'] = blocked
        if check_url_reputation:
            result['url_analysis']['reputation'] = blocked
        if observation_url and http_consent:
            result['redirect_chain'] = {**blocked, 'hops': []}
        if address:
            row = result['ip_info']['addresses'][0]
            if dns_consent:
                row['reverse_dns'] = blocked
            if reputation_consent:
                row['reputation'] = blocked
        return finish_target(result)
    for key, label in (('dns', 'dns'), ('registration', 'registration'), ('domain_reputation', 'reputation')):
        if key in completed:
            result['domain_info'][label] = completed[key]
    if 'url_reputation' in completed:
        result['url_analysis']['reputation'] = completed['url_reputation']
    if 'redirect' in completed:
        result['redirect_chain'] = {'hops': [], **completed['redirect']}
    if 'ips' in completed:
        result['ip_info'] = {'addresses': [], 'open_ports': module('not_supported'), **completed['ips']}
    if progress is not None:
        progress('external_finished')
    return finish_target(result)
