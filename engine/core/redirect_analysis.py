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
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qsl, urlencode
import httpx
from tldextract import TLDExtract
from core.public_http import resolve_public

MAX_REDIRECTS = 5
DEADLINE = 5
HEADER_LIMIT = 16 * 1024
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


def fetch_headers(url, deadline):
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
        if url.scheme == 'https':
            connection = ssl.create_default_context().wrap_socket(connection, server_hostname=url.host)
        connection.settimeout(max(.001, deadline - time.monotonic()))
        host = url.netloc.decode('ascii')
        request = b'GET ' + url.raw_path + b' HTTP/1.1\r\nHost: ' + host.encode('ascii') + b'\r\nUser-Agent: AmanLink-Redirect-Observer/1.0\r\nAccept: */*\r\nConnection: close\r\n\r\n'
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
            return response.status, locations, technology_hints
        finally:
            response.close()  # Do not call read(), even for zero-length or redirect bodies.
    finally:
        connection.close()


def observe(url, consent, fetch=fetch_headers, clock=time.monotonic):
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
            response = fetch(current, deadline)
            # Keep injected/legacy two-field readers usable; they simply have no
            # technology metadata. The production header reader returns three.
            if not isinstance(response, (tuple, list)) or len(response) not in (2, 3):
                raise StopLookup('unsupported_response')
            status, locations = response[:2]
            technology_hints = response[2] if len(response) == 3 else []
            if not isinstance(technology_hints, list) or len(technology_hints) > 10:
                raise StopLookup('unsupported_response')
            technology_hints = [item for item in technology_hints if isinstance(item, dict)
                and item.get('technology') in TECHNOLOGY_HEADER
                and TECHNOLOGY_HEADER[item['technology']] == item.get('source_header')]
            if clock() >= deadline:
                raise StopLookup('timeout')
            out['hops'].append({'url': display_url(current), 'http_status': status,
                'registered_domain': registered_domain(current.host), 'technology_hints': technology_hints})
            if status == 429:
                raise StopLookup('rate_limited')
            if status not in (301, 302, 303, 307, 308):
                if 300 <= status < 400 or status < 200:
                    raise StopLookup('unsupported_response')
                out.update(status='complete', reason='observed', final_registered_domain=registered_domain(current.host))
                return out
            if len(locations) != 1 or not locations[0].strip() or len(locations[0]) > 2000:
                raise StopLookup('invalid_location')
            if index == MAX_REDIRECTS:
                raise StopLookup('hop_limit')
            current = validate_url(urljoin(str(current), locations[0].strip()))
    except StopLookup as error:
        out['reason'] = str(error)
    except (TimeoutError, socket.timeout):
        out['reason'] = 'timeout'
    except Exception:
        out['reason'] = 'network_error'
    return out


def isolated_redirects(url, consent):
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
            output, _ = process.communicate(json.dumps({'url': url, 'consent': True}).encode(), timeout=remaining)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            return {**fallback, 'reason': 'timeout'}
        if process.returncode != 0 or len(output) > 20000:
            return {**fallback, 'reason': 'worker_unavailable'}
        return json.loads(output)
    except Exception:
        return {**fallback, 'reason': 'worker_unavailable'}
    finally:
        if process is not None and process.poll() is None:
            process.kill()
            process.communicate()
        _slots.release()
