"""Ephemeral header-only redirect observation; no verdict, storage or page execution."""
import http.client
import io
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import ssl
import subprocess
import sys
import threading
import time
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qsl, urlencode
import httpx
from tldextract import TLDExtract
from core.public_http import resolve_public
from core.page_text import project_page_text

MAX_REDIRECTS = 5
DEADLINE = 5
HEADER_LIMIT = 16 * 1024
HEAD_PREFIX_LIMIT = 8192
PAGE_PREFIX_LIMIT = 64 * 1024
_slots = threading.BoundedSemaphore(4)
_extract = TLDExtract(suffix_list_urls=(), cache_dir=None)
TECHNOLOGY_SIGNATURES = {
    'server': (
        ('apache_http_server', re.compile(r'\bapache(?:/|\b)', re.I)),
        ('caddy', re.compile(r'\bcaddy(?:/|\b)', re.I)),
        ('cloudflare', re.compile(r'\bcloudflare\b', re.I)),
        ('envoy', re.compile(r'\benvoy(?:/|\b)', re.I)),
        ('gunicorn', re.compile(r'\bgunicorn(?:/|\b)', re.I)),
        ('iis', re.compile(r'\bmicrosoft-iis(?:/|\b)', re.I)),
        ('kestrel', re.compile(r'\bkestrel(?:/|\b)', re.I)),
        ('litespeed', re.compile(r'\blitespeed(?:/|\b)', re.I)),
        ('nginx', re.compile(r'\bnginx(?:/|\b)', re.I)),
        ('openresty', re.compile(r'\bopenresty(?:/|\b)', re.I)),
    ),
    'x-powered-by': (
        ('asp_net', re.compile(r'\basp\.net\b', re.I)),
        ('express', re.compile(r'\bexpress\b', re.I)),
        ('next_js', re.compile(r'\bnext\.js\b', re.I)),
        ('php', re.compile(r'\bphp(?:/|\b)', re.I)),
        ('phusion_passenger', re.compile(r'\bphusion passenger\b', re.I)),
    ),
}
TECHNOLOGY_HEADER = {technology: header for header, signatures in TECHNOLOGY_SIGNATURES.items()
                     for technology, _ in signatures}


class StopLookup(Exception):
    pass


def validate_url(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 2000 or re.search(r'[\x00-\x20\x7f\\]', value):
        raise StopLookup('invalid_url')
    try:
        url = httpx.URL(value)
        if url.scheme not in ('http', 'https') or not url.host or url.userinfo or url.port not in (None, 80 if url.scheme == 'http' else 443):
            raise ValueError()
        if len(str(url)) > 2000:
            raise ValueError()
        return url.copy_with(fragment=None)
    except (ValueError, httpx.InvalidURL):
        raise StopLookup('invalid_url') from None


def registered_domain(host):
    try:
        ipaddress.ip_address(host)
        return None
    except ValueError:
        parts = _extract(host)
        return parts.top_domain_under_public_suffix or None


def display_url(url):
    parts = urlsplit(str(url))
    query = [(key, '[redacted]' if re.search(r'secret|token|password|passwd|api.?key|otp|authorization', key, re.I) else value)
             for key, value in parse_qsl(parts.query, keep_blank_values=True)]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), ''))


class HeaderReader(io.RawIOBase):
    """HTTPResponse.readline consumes bytes one at a time, with no body read-ahead."""
    def __init__(self, connection):
        self.connection = connection
        self.remaining = HEADER_LIMIT

    def readable(self):
        return True

    def read(self, size=-1):
        if size < 0:
            raise StopLookup('read_limit_required')
        if size <= 1:
            return super().read(size)
        # http.client expects its chunk decoder's reads to fill the request or reach EOF.
        content = bytearray()
        while len(content) < size:
            chunk = super().read(size - len(content))
            if not chunk:
                break
            content.extend(chunk)
        return bytes(content)

    def readinto(self, buffer):
        if self.remaining <= 0:
            raise StopLookup('headers_too_large')
        data = self.connection.recv(min(len(buffer), self.remaining))
        self.remaining -= len(data)
        buffer[:len(data)] = data
        return len(data)


class HeaderSocket:
    def __init__(self, connection):
        self.connection = connection

    def makefile(self, *args, **kwargs):
        return HeaderReader(self.connection)


class RefreshParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.values = []
        self.in_head = True
        self.base_href_present = False
        self.inert_depth = 0

    def handle_endtag(self, tag):
        if tag in ('template', 'noscript') and self.inert_depth:
            self.inert_depth -= 1
            return
        if self.inert_depth:
            return
        if tag == 'head':
            self.in_head = False

    def handle_starttag(self, tag, attrs):
        if tag in ('template', 'noscript'):
            self.inert_depth += 1
            return
        if self.inert_depth:
            return
        if tag == 'body':
            self.in_head = False
        if self.in_head and tag == 'base' and dict(attrs).get('href'):
            self.base_href_present = True
        if self.in_head and tag == 'meta':
            attributes = dict(attrs)
            if (attributes.get('http-equiv') or '').strip().casefold() == 'refresh':
                self.values.append(attributes.get('content') or '')


def parse_refresh(values):
    if len(values) != 1 or len(values[0]) > 2048:
        return None
    match = re.fullmatch(r'\s*(\d{1,4})(?:\.\d{1,3})?\s*;\s*url\s*=\s*(.+?)\s*', values[0], re.I)
    if not match:
        return None
    return match[2].strip('"\'') or None


def read_body_prefix(response, content, limit):
    while len(content) < limit:
        chunk = response.read(min(8192, limit - len(content)))
        if not chunk:
            break
        content.extend(chunk)


def parse_html_prefix(content, charset):
    html = content.decode(charset, errors='replace')
    parser = RefreshParser()
    parser.feed(html)
    return html, parser


def unresolved_refresh(preview, reason, size, state='inconclusive'):
    if preview is not None:
        preview['refresh_issue'] = reason
    return state, None, size


def inspect_refresh(response, *, preview=None):
    values = response.headers.get_all('Refresh', [])
    if destination := parse_refresh(values):
        return 'http_refresh', destination, 0
    content_type = response.headers.get_content_type()
    if content_type != 'text/html':
        if values:
            return unresolved_refresh(preview, 'ambiguous_refresh_header', 0)
        return 'not_applicable', None, 0
    if response.headers.get('Content-Encoding', 'identity').lower() != 'identity':
        return unresolved_refresh(preview, 'unsupported_page_encoding', 0)
    content = bytearray()
    try:
        # The worker deadline covers both reads. Leave room for chunk framing.
        response.fp.remaining = (PAGE_PREFIX_LIMIT if preview is not None else HEAD_PREFIX_LIMIT) + 4096
        read_body_prefix(response, content, HEAD_PREFIX_LIMIT)
    except (OSError, http.client.HTTPException, StopLookup):
        return unresolved_refresh(preview, 'page_body_unavailable', None, state='unavailable')
    charset = response.headers.get_content_charset()
    if charset not in ('utf-8', 'windows-1256', 'iso-8859-6', 'windows-1252', 'iso-8859-1'):
        charset = 'utf-8'
    html, parser = parse_html_prefix(content, charset)
    limit = HEAD_PREFIX_LIMIT
    read_failed = False
    if preview is not None:
        excerpt = project_page_text(html)
        may_follow = not values and not parser.base_href_present and parse_refresh(parser.values)
        if len(content) == HEAD_PREFIX_LIMIT and (parser.in_head or (not may_follow and not (excerpt and excerpt['blocks']))):
            limit = PAGE_PREFIX_LIMIT
            try:
                read_body_prefix(response, content, limit)
            except (OSError, http.client.HTTPException, StopLookup):
                read_failed = True
            if len(content) > HEAD_PREFIX_LIMIT:
                html, parser = parse_html_prefix(content, charset)
                excerpt = project_page_text(html)
        if excerpt is not None:
            preview['page_text'] = excerpt
    if values:
        return unresolved_refresh(preview, 'ambiguous_refresh_header', len(content))
    if parser.in_head and (len(content) == limit or read_failed):
        issue = 'page_body_unavailable' if read_failed else 'html_head_limit'
        return unresolved_refresh(preview, issue, len(content))
    destination = parse_refresh(parser.values)
    if destination and not parser.base_href_present:
        return 'meta_refresh', destination, len(content)
    if parser.values:
        return unresolved_refresh(preview, 'ambiguous_meta_refresh', len(content))
    return 'not_found', None, len(content)


def framing_policy(headers):
    restrictions = []
    for value in headers.get_all('Content-Security-Policy', []):
        for policy in value.split(','):
            for directive in policy.split(';'):
                tokens = directive.lower().split()
                if tokens and tokens[0] == 'frame-ancestors':
                    source_set = set(tokens[1:])
                    if not source_set or source_set == {"'none'"}:
                        return 'denied'
                    if source_set == {"'self'"}:
                        restrictions.append('same_origin')
                    elif source_set != {'*'}:
                        restrictions.append('restricted')
                    else:
                        restrictions.append('unrestricted')
                    break  # The first occurrence in each enforced policy applies.
    if restrictions:
        return next((state for state in ('restricted', 'same_origin') if state in restrictions), 'unrestricted')
    options = {token.strip().lower() for value in headers.get_all('X-Frame-Options', []) for token in value.split(',')}
    if 'deny' in options:
        return 'denied'
    if options == {'sameorigin'}:
        return 'same_origin'
    return 'restricted' if options else 'unrestricted'


def fetch_headers(url, deadline, *, include_details=False):
    try:
        addresses = resolve_public(url.host)
    except Exception:
        raise StopLookup('blocked_or_dns') from None
    # Use a numeric address, never resolve the original hostname again after validation.
    address = addresses[0]
    family = socket.AF_INET6 if ':' in address else socket.AF_INET
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise StopLookup('timeout')
    connection = socket.socket(family, socket.SOCK_STREAM)
    try:
        connection.settimeout(remaining)
        connection.connect((address, url.port or (443 if url.scheme == 'https' else 80)))
        tls = {'status': 'not_applicable'}
        if url.scheme == 'https':
            try:
                connection = ssl.create_default_context().wrap_socket(connection, server_hostname=url.host)
            except ssl.SSLCertVerificationError:
                if include_details:
                    raise StopLookup('certificate_verification_failed') from None
                raise
            if include_details:
                certificate = connection.getpeercert()
                tls = {'status': 'completed', 'version': connection.version(),
                       'not_before': certificate.get('notBefore'), 'not_after': certificate.get('notAfter')}
                for key in ('subject', 'issuer'):
                    tls[key] = next((value[:200] for row in certificate.get(key, ()) for name, value in row
                                     if name == 'commonName'), None)
        connection.settimeout(max(.001, deadline - time.monotonic()))
        host = url.netloc.decode('ascii')
        request = (b'GET ' + url.raw_path + b' HTTP/1.1\r\nHost: ' + host.encode('ascii')
                   + b'\r\nUser-Agent: AmanLink-Redirect-Observer/1.0\r\nAccept: */*\r\n'
                     b'Accept-Encoding: identity\r\nConnection: close\r\n\r\n')
        connection.sendall(request)
        response = http.client.HTTPResponse(HeaderSocket(connection))
        try:
            response.begin()
            if not 100 <= response.status <= 599:
                raise StopLookup('unsupported_response')
            locations = response.headers.get_all('Location', [])
            technology_hints = []
            for header, signatures in TECHNOLOGY_SIGNATURES.items():
                for value in response.headers.get_all(header.title(), [])[:4]:
                    if not isinstance(value, str) or len(value) > 512:
                        continue
                    for technology, pattern in signatures:
                        if pattern.search(value):
                            technology_hints.append({'technology': technology, 'source_header': header})
            technology_hints = list({(item['technology'], item['source_header']): item for item in technology_hints}.values())
            if include_details:
                allowed = ('Content-Type', 'Strict-Transport-Security', 'X-Content-Type-Options',
                           'X-Frame-Options', 'Referrer-Policy')
                headers = {name.lower(): response.headers[name][:256] for name in allowed if name in response.headers}
                details = {'headers': headers, 'tls': tls, 'connected_ip': address,
                           'framing_policy': framing_policy(response.headers),
                           'content_security_policy_present': 'Content-Security-Policy' in response.headers}
                if 200 <= response.status < 300 and response.status != 204 and response.fp is not None:
                    refresh, destination, size = inspect_refresh(response, preview=details)
                    details.update(refresh_status=refresh, refresh_destination=destination, body_bytes_read=size)
                return response.status, locations, technology_hints, details
            return response.status, locations, technology_hints
        finally:
            response.close()  # Do not call read(), even for zero-length or redirect bodies.
    finally:
        connection.close()


def observe(url, consent, fetch=fetch_headers, clock=time.monotonic, *, include_details=False):
    out = {'status': 'inconclusive', 'reason': 'consent_required', 'hops': [], 'final_registered_domain': None, 'body_bytes_read': 0}
    if consent is not True:
        return out
    deadline = clock() + DEADLINE
    seen = set()
    try:
        current = validate_url(url)
        for index in range(MAX_REDIRECTS + 1):
            if clock() >= deadline:
                raise StopLookup('timeout')
            if str(current) in seen:
                raise StopLookup('loop')
            seen.add(str(current))
            response = fetch(current, deadline, include_details=True) if include_details else fetch(current, deadline)
            # Keep injected/legacy two-field readers usable; they simply have no
            # technology metadata. The production header reader returns three.
            if not isinstance(response, (tuple, list)) or len(response) not in (2, 3, 4):
                raise StopLookup('unsupported_response')
            status, locations = response[:2]
            technology_hints = response[2] if len(response) >= 3 and not include_details else []
            if not isinstance(technology_hints, list) or len(technology_hints) > 10:
                raise StopLookup('unsupported_response')
            technology_hints = [item for item in technology_hints if isinstance(item, dict)
                and item.get('technology') in TECHNOLOGY_HEADER
                and TECHNOLOGY_HEADER[item['technology']] == item.get('source_header')]
            if clock() >= deadline:
                raise StopLookup('timeout')
            hop = {'url': str(current.copy_with(query=None)) if include_details else display_url(current),
                   'http_status': status, 'registered_domain': registered_domain(current.host),
                   'technology_hints': technology_hints}
            if include_details and len(response) == 4:
                hop.update({key: value for key, value in response[3].items() if key not in ('refresh_destination', 'page_text')})
                read = response[3].get('body_bytes_read', 0)
                out['body_bytes_read'] = (out['body_bytes_read'] + read
                                          if read is not None and out['body_bytes_read'] is not None else None)
            out['hops'].append(hop)
            if status == 429:
                raise StopLookup('rate_limited')
            http_redirect = status in (301, 302, 303, 307, 308)
            refresh_target = response[3].get('refresh_destination') if include_details and len(response) == 4 else None
            if not http_redirect and not refresh_target:
                if 300 <= status < 400 or status < 200:
                    raise StopLookup('unsupported_response')
                if include_details and len(response) == 4 and (page_text := response[3].get('page_text')):
                    out['page_text'] = page_text
                if hop.get('refresh_status') in ('inconclusive', 'unavailable'):
                    raise StopLookup(hop.get('refresh_issue', 'refresh_inconclusive'))
                out.update(status='complete', reason='observed', final_registered_domain=registered_domain(current.host))
                if include_details:
                    out['final_url'] = hop['url']
                return out
            if http_redirect:
                if len(locations) != 1 or not locations[0].strip() or len(locations[0]) > 2000:
                    raise StopLookup('invalid_location')
                destination = locations[0].strip()
                if include_details:
                    hop['redirect_type'] = 'http_status'
            else:
                destination = refresh_target
                hop['redirect_type'] = hop['refresh_status']
            if index == MAX_REDIRECTS:
                raise StopLookup('hop_limit')
            current = validate_url(urljoin(str(current), destination))
    except StopLookup as error:
        out['reason'] = str(error)
    except (TimeoutError, socket.timeout):
        out['reason'] = 'timeout'
    except Exception:
        out['reason'] = 'network_error'
    return out


def isolated_redirects(url, consent, *, include_details=False):
    """No URL in argv/env, no credentials inherited, no files or shared worker state."""
    fallback = {'status': 'inconclusive', 'reason': 'consent_required', 'hops': [], 'final_registered_domain': None, 'body_bytes_read': 0}
    if consent is not True:
        return fallback
    try:
        validate_url(url)
    except StopLookup:
        return {**fallback, 'reason': 'invalid_url'}
    if not _slots.acquire(blocking=False):
        return {**fallback, 'reason': 'busy'}
    process = None
    started = time.monotonic()
    try:
        env = {key: os.environ[key] for key in ('SystemRoot', 'SYSTEMROOT', 'WINDIR') if key in os.environ}
        process = subprocess.Popen([sys.executable, '-I', '-B', str(Path(__file__).with_name('redirect_worker.py'))],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), close_fds=True)
        remaining = DEADLINE - (time.monotonic() - started)
        if remaining <= 0:
            # Process creation itself is not interruptible on every OS. Never release
            # the input URL to a worker whose execution budget already expired.
            process.kill()
            process.communicate()
            return {**fallback, 'reason': 'timeout'}
        try:
            output, _ = process.communicate(json.dumps({'url': url, 'consent': True,
                **({'include_details': True} if include_details else {})}).encode(), timeout=remaining)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            return {**fallback, 'reason': 'timeout'}
        if process.returncode != 0 or len(output) > (50000 if include_details else 20000):
            return {**fallback, 'reason': 'worker_unavailable'}
        return json.loads(output)
    except Exception:
        return {**fallback, 'reason': 'worker_unavailable'}
    finally:
        if process is not None and process.poll() is None:
            process.kill()
            process.communicate()
        _slots.release()
