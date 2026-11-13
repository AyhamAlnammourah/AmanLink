"""Consented direct HIBP account lookup; never log or cache identity/results."""
import hashlib
import json
import logging
import re
import time
from contextvars import ContextVar
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote

import httpx
from core.public_http import PublicAsyncHTTPTransport
from config import provider_settings

SOURCE = 'https://haveibeenpwned.com/'
_sensitive = ContextVar('hibp_sensitive_request', default=False)
_cooldowns = {}


class _SuppressSensitiveTransport(logging.Filter):
    def filter(self, record):
        return not _sensitive.get()


_filter = _SuppressSensitiveTransport()


def _protect_logs():
    # HTTPX info includes the URL; httpcore debug can include request headers.
    names = set(logging.root.manager.loggerDict) | {'httpx', 'httpcore.connection',
        'httpcore.http11', 'httpcore.http2', 'httpcore.proxy', 'httpcore.socks'}
    for name in names:
        if name == 'httpx' or name.startswith('httpcore.'):
            logger = logging.getLogger(name)
            if _filter not in logger.filters:
                logger.addFilter(_filter)


def retry_seconds(value):
    try:
        seconds = int(value)
    except (TypeError, ValueError):
        try:
            seconds = int((parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            seconds = 60
    return max(1, min(seconds, 86400))


def _unavailable(reason, **extra):
    return {'status': 'inconclusive', 'reason': reason, 'count': None, 'breaches': [],
            'checked_externally': False, **extra}


def _breaches(payload):
    if not isinstance(payload, list):
        raise ValueError()
    output, seen = [], set()
    for item in payload:
        if not isinstance(item, dict):
            raise ValueError()
        name, day, classes = item.get('Name'), item.get('BreachDate'), item.get('DataClasses')
        if not isinstance(name, str) or not name.strip() or len(name) > 300:
            raise ValueError()
        if not isinstance(day, str) or len(day) != 10:
            raise ValueError()
        date.fromisoformat(day)
        if not isinstance(classes, list) or any(not isinstance(v, str) or len(v) > 200 for v in classes):
            raise ValueError()
        if name in seen:
            raise ValueError()
        seen.add(name)
        flags = {}
        for key in ('IsVerified', 'IsFabricated', 'IsSpamList', 'IsMalware'):
            if key in item:
                if not isinstance(item[key], bool):
                    raise ValueError()
                flags[key] = item[key]
        output.append({'name': name, 'date': day, 'data_classes': classes, **flags})
    return output


async def check_hibp(email, user_consent=False, client=None):
    if user_consent is not True:
        return _unavailable('consent_required')
    key = provider_settings.hibp_api_key
    if not key or not re.fullmatch(r'[a-fA-F0-9]{32}', key):
        return _unavailable('not_configured')
    credential = hashlib.sha256(key.encode()).digest()
    now = time.monotonic()
    for saved, expires in list(_cooldowns.items()):
        if expires <= now:
            del _cooldowns[saved]
    if credential in _cooldowns:
        return _unavailable('rate_limited', retry_after_seconds=max(1, int(_cooldowns[credential] - now)))
    token = _sensitive.set(True)
    try:
        if client is None:
            async with httpx.AsyncClient(transport=PublicAsyncHTTPTransport(), trust_env=False, timeout=5, follow_redirects=False) as transport:
                _protect_logs()
                return await _request(transport, email, key, credential)
        _protect_logs()
        return await _request(client, email, key, credential)
    except httpx.TimeoutException:
        return _unavailable('timeout', checked_externally=True)
    except httpx.HTTPError:
        return _unavailable('network_error', checked_externally=True)
    except (ValueError, TypeError, KeyError, UnicodeError):
        return _unavailable('invalid_response', checked_externally=True)
    finally:
        _sensitive.reset(token)


async def _request(client, email, key, credential):
    url = 'https://haveibeenpwned.com/api/v3/breachedaccount/' + quote(email, safe='')
    async with client.stream('GET', url, headers={'hibp-api-key': key,
        'user-agent': 'AmanLink-Engine/1.0', 'Accept': 'application/json'},
        params={'truncateResponse': 'false'}, timeout=5, follow_redirects=False) as response:
        code = response.status_code
        if code == 404:
            return {'status': 'not_found', 'count': 0, 'breaches': [], 'checked_externally': True}
        if code == 429:
            seconds = retry_seconds(response.headers.get('Retry-After'))
            if len(_cooldowns) >= 64:
                _cooldowns.pop(next(iter(_cooldowns)))
            _cooldowns[credential] = time.monotonic() + seconds
            return _unavailable('rate_limited', retry_after_seconds=seconds, checked_externally=True)
        if code != 200:
            reason = {400: 'invalid_email', 401: 'unauthorized', 403: 'forbidden', 503: 'service_unavailable'}.get(code, 'provider_error')
            return _unavailable(reason, checked_externally=True)
        body = bytearray()
        async for chunk in response.aiter_bytes():
            body.extend(chunk)
            if len(body) > 2 * 1024 * 1024:
                return _unavailable('invalid_response', checked_externally=True)
        breaches = _breaches(json.loads(body))
        return {'status': 'found' if breaches else 'not_found', 'count': len(breaches),
                'breaches': breaches, 'checked_externally': True}
