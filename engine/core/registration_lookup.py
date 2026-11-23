"""Authoritative registration metadata. Raw responses and contacts are not cached."""
import copy
import ipaddress
import json
import re
import socket
import time
from collections import OrderedDict
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from threading import RLock
from urllib.parse import quote, urljoin, urlsplit

import httpx
import dns.exception
from core.public_http import PublicHTTPTransport, resolve_public
from tldextract import TLDExtract

BOOTSTRAP_URL = 'https://data.iana.org/rdap/dns.json'
TIMEOUT = 5
BOOTSTRAP_TTL = 24 * 60 * 60
RESULT_TTL = 60 * 60
MAX_RESPONSE = 2 * 1024 * 1024
_suffixes = TLDExtract(suffix_list_urls=(), cache_dir=None)


class LookupUnavailable(Exception):
    def __init__(self, reason, retry_after=None):
        super().__init__(reason)
        self.reason = reason
        self.retry_after = retry_after


def normalize_domain(value):
    value = value.strip()
    if not value or any(char.isspace() for char in value) or '\\' in value:
        raise ValueError('invalid_domain')
    parsed = urlsplit(value if '://' in value else 'https://' + value)
    if parsed.scheme not in ('http', 'https') or parsed.username or parsed.password:
        raise ValueError('invalid_domain')
    _ = parsed.port
    host = (parsed.hostname or '').rstrip('.').encode('idna').decode('ascii').lower()
    if len(host) > 253 or not re.fullmatch(r'[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?', host):
        raise ValueError('invalid_domain')
    if any(not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', label) for label in host.split('.')):
        raise ValueError('invalid_domain')
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ValueError('invalid_domain')
    parts = _suffixes(host)
    if not parts.domain or not parts.suffix:
        raise ValueError('invalid_domain')
    return host, parts.domain + '.' + parts.suffix


def parse_date(value):
    if isinstance(value, list):
        value = value[0] if value else None
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
        except ValueError:
            return None
    else:
        return None
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)


def registration_metadata(data, domain):
    if not isinstance(data, dict) or data.get('objectClassName') != 'domain':
        raise LookupUnavailable('invalid_response')
    try:
        returned = data['ldhName'].rstrip('.').encode('idna').decode('ascii').lower()
    except (KeyError, AttributeError, UnicodeError):
        raise LookupUnavailable('invalid_response') from None
    if returned != domain:
        raise LookupUnavailable('domain_mismatch')
    fields = {'registration': 'creation_date', 'expiration': 'expiration_date', 'last changed': 'last_changed'}
    result = {'registered_domain': domain, 'name_servers': [], 'status': [], 'registrar': None,
              'creation_date': None, 'expiration_date': None, 'last_changed': None, 'redacted': False}
    for event in data.get('events', []):
        if isinstance(event, dict) and event.get('eventAction') in fields:
            date = parse_date(event.get('eventDate'))
            if date:
                key = fields[event['eventAction']]
                # Preserve the earliest registration and latest changed/expiration event.
                existing = parse_date(result[key])
                if existing is None or (date < existing if key == 'creation_date' else date > existing):
                    result[key] = date.isoformat()
    result['name_servers'] = sorted({
        item['ldhName'].lower().rstrip('.') for item in data.get('nameservers', [])
        if isinstance(item, dict) and isinstance(item.get('ldhName'), str)
    })
    result['status'] = [item for item in data.get('status', []) if isinstance(item, str)]
    entities = data.get('entities', [])
    for entity in entities:
        if not isinstance(entity, dict) or 'registrar' not in entity.get('roles', []):
            continue
        card = entity.get('vcardArray', [])
        if isinstance(card, list) and len(card) == 2 and isinstance(card[1], list):
            names = [row[3] for row in card[1] if isinstance(row, list) and len(row) > 3
                     and row[0] == 'fn' and isinstance(row[3], str)]
            if names:
                result['registrar'] = names[0][:500]
                break
    # Detect explicit redaction/privacy markers, without retaining registrant fields.
    text = json.dumps({key: data.get(key) for key in ('redacted', 'notices', 'remarks', 'entities')}).casefold()
    result['redacted'] = bool(data.get('redacted')) or any(
        word in text for word in ('redacted', 'privacy', 'data protected', 'not disclosed'))
    return result


class _PageText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data.strip())


class RegistrationLookup:
    def __init__(self, client=None, clock=time.monotonic, *, cache_domains=True):
        self.client = client
        self.clock = clock
        self.cache = OrderedDict()
        self.lock = RLock()
        self.cache_domains = cache_domains

    def _cached(self, key):
        with self.lock:
            item = self.cache.get(key)
            if item is None:
                return None
            expires, value = item
            if expires <= self.clock():
                del self.cache[key]
                return None
            self.cache.move_to_end(key)
            return copy.deepcopy(value)

    def _save(self, key, value, ttl):
        with self.lock:
            self.cache[key] = (self.clock() + ttl, copy.deepcopy(value))
            self.cache.move_to_end(key)
            while len(self.cache) > 2048:
                self.cache.popitem(last=False)

    def _timeout(self, deadline):
        remaining = TIMEOUT if deadline is None else deadline - self.clock()
        if remaining <= 0:
            raise LookupUnavailable('timeout')
        return min(TIMEOUT, remaining)

    def _request(self, client, url, deadline=None):
        for redirects in range(4):
            target = urlsplit(url)
            if target.scheme != 'https' or not target.hostname or target.username or target.password:
                raise LookupUnavailable('insecure_endpoint')
            try:
                address = ipaddress.ip_address(target.hostname)
            except ValueError:
                if target.hostname == 'localhost' or target.hostname.endswith('.localhost'):
                    raise LookupUnavailable('unsafe_endpoint')
            else:
                if not address.is_global:
                    raise LookupUnavailable('unsafe_endpoint')
            origin = target.scheme + '://' + target.netloc
            cooldown = self._cached(('cooldown', origin))
            if cooldown is not None:
                raise LookupUnavailable('rate_limited', max(1, int(cooldown - self.clock())))
            try:
                with client.stream('GET', url, timeout=self._timeout(deadline), follow_redirects=False) as response:
                    if response.status_code in (429, 503):
                        retry = response.headers.get('Retry-After', '60')
                        try:
                            seconds = int(retry)
                        except ValueError:
                            try:
                                seconds = int((parsedate_to_datetime(retry) - datetime.now(timezone.utc)).total_seconds())
                            except (ValueError, TypeError, OverflowError):
                                seconds = 60
                        seconds = max(1, min(seconds, BOOTSTRAP_TTL))
                        self._save(('cooldown', origin), self.clock() + seconds, seconds)
                        raise LookupUnavailable('rate_limited', seconds)
                    if response.status_code in (301, 302, 303, 307, 308):
                        location = response.headers.get('Location')
                        if not location or redirects == 3:
                            raise LookupUnavailable('redirect_limit')
                        url = urljoin(str(response.url), location)
                        continue
                    if response.status_code == 404:
                        raise LookupUnavailable('not_found')
                    response.raise_for_status()
                    body = bytearray()
                    for chunk in response.iter_bytes():
                        self._timeout(deadline)
                        body.extend(chunk)
                        if len(body) > MAX_RESPONSE:
                            raise LookupUnavailable('response_too_large')
                    return bytes(body), str(response.url)
            except httpx.TimeoutException:
                raise LookupUnavailable('timeout') from None
            except httpx.HTTPError:
                raise LookupUnavailable('network_error') from None
        raise LookupUnavailable('redirect_limit')

    def _bootstrap(self, client, deadline=None):
        cached = self._cached(('bootstrap',))
        if cached is not None:
            return cached
        body, _ = self._request(client, BOOTSTRAP_URL, deadline)
        try:
            data = json.loads(body)
            services = data['services']
            valid = isinstance(services, list) and bool(services) and all(
                isinstance(row, list) and len(row) == 2 and isinstance(row[0], list)
                and isinstance(row[1], list) and bool(row[1])
                and all(isinstance(item, str) for item in row[0] + row[1]) for row in services)
            if not valid:
                raise ValueError()
        except (ValueError, KeyError, TypeError):
            raise LookupUnavailable('bootstrap_invalid') from None
        self._save(('bootstrap',), services, BOOTSTRAP_TTL)
        return services

    def _delegation(self, client, tld, deadline=None):
        cached = self._cached(('delegation', tld))
        if cached is not None:
            return cached
        body, source = self._request(client, 'https://www.iana.org/domains/root/db/' + quote(tld) + '.html', deadline)
        page = _PageText()
        page.feed(body.decode('utf-8', errors='replace'))
        text = ' '.join(page.parts)
        server = re.search(r'WHOIS Server\s+([a-z0-9.-]+)', text, re.I)
        metadata = {'country_code': 'country-code top-level domain' in text.lower(),
                    'whois_server': server.group(1).lower() if server else None, 'source': source}
        self._save(('delegation', tld), metadata, BOOTSTRAP_TTL)
        return metadata

    def _whois(self, domain, delegation, deadline=None):
        server = delegation['whois_server']
        if not server or not re.fullmatch(r'[a-z0-9.-]+', server):
            raise LookupUnavailable('whois_unavailable')
        try:
            addresses=resolve_public(server)
            with socket.create_connection((addresses[0], 43), timeout=self._timeout(deadline)) as stream:
                stream.settimeout(self._timeout(deadline))
                stream.sendall((domain + '\r\n').encode('ascii'))
                body = bytearray()
                while True:
                    if deadline is not None:
                        stream.settimeout(self._timeout(deadline))
                    chunk = stream.recv(8192)
                    if not chunk:
                        break
                    body.extend(chunk)
                    if len(body) > MAX_RESPONSE:
                        raise LookupUnavailable('response_too_large')
            from whois.parser import WhoisEntry
            record = WhoisEntry.load(domain, body.decode('utf-8', errors='replace'))
        except (OSError, ImportError, ValueError, dns.exception.DNSException):
            raise LookupUnavailable('whois_unavailable') from None
        if not record or not record.get('domain_name'):
            raise LookupUnavailable('whois_unavailable')
        names = record['domain_name']
        names = names if isinstance(names, list) else [names]
        if domain not in [str(name).lower().rstrip('.') for name in names]:
            raise LookupUnavailable('domain_mismatch')
        registrar = record.get('registrar')
        if isinstance(registrar, list):
            registrar = next((name for name in registrar if isinstance(name, str)), None)
        result = {'registered_domain': domain, 'registrar': registrar[:500] if isinstance(registrar, str) else None,
                  'name_servers': [], 'status': [], 'redacted': False}
        for original, key in [('creation_date', 'creation_date'), ('expiration_date', 'expiration_date'), ('updated_date', 'last_changed')]:
            date = parse_date(record.get(original))
            result[key] = date.isoformat() if date else None
        for original, key in [('name_servers', 'name_servers'), ('status', 'status')]:
            value = record.get(original) or []
            result[key] = [str(item) for item in (value if isinstance(value, list) else [value])]
        result['redacted'] = any(word in body.decode('utf-8', errors='replace').lower()
                                 for word in ('redacted', 'privacy', 'not disclosed'))
        result.update(source='whois://' + server, lookup_method='whois')
        return result

    def lookup(self, domain, *, budget=None):
        deadline = self.clock() + budget if budget is not None else None
        cached = self._cached(('domain', domain)) if self.cache_domains else None
        if cached is not None:
            return {**cached, 'cache_hit': True}
        if self.client is None:
            with httpx.Client(transport=PublicHTTPTransport(),trust_env=False,timeout=TIMEOUT, headers={'Accept': 'application/rdap+json, application/json'}) as client:
                return self._lookup(client, domain, deadline)
        return self._lookup(self.client, domain, deadline)

    def _lookup(self, client, domain, deadline=None):
        services = self._bootstrap(client, deadline)
        matches = [(suffix, urls) for suffixes, urls in services for suffix in suffixes
                   if domain == suffix or domain.endswith('.' + suffix)]
        if matches:
            _, urls = max(matches, key=lambda item: len(item[0]))
            base = next((url for url in urls if url.startswith('https://')), None)
            if base is None:
                raise LookupUnavailable('insecure_endpoint')
            body, source = self._request(client, base.rstrip('/') + '/domain/' + quote(domain, safe=''), deadline)
            try:
                result = registration_metadata(json.loads(body), domain)
            except (ValueError, TypeError, KeyError, AttributeError):
                raise LookupUnavailable('invalid_response') from None
            result.update(source=source, lookup_method='rdap')
        else:
            delegation = self._delegation(client, domain.rsplit('.', 1)[1], deadline)
            if not delegation['country_code']:
                raise LookupUnavailable('rdap_unavailable')
            result = self._whois(domain, delegation, deadline)
        result.update(fetched_at=datetime.now(timezone.utc).isoformat(), cache_hit=False)
        if self.cache_domains:
            self._save(('domain', domain), result, RESULT_TTL)
        return result
