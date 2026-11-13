"""VirusTotal GET-by-SHA256 only, with an explicit consent boundary."""
import json
import re
import httpx
from core.public_http import PublicAsyncHTTPTransport
from config import provider_settings
from external.hibp import _sensitive, _protect_logs, retry_seconds

SOURCE = 'https://www.virustotal.com/'


def unavailable(reason, attempted=False, retry=None):
    return {'status': 'inconclusive', 'reason': reason, 'stats': None,
            'attempted': attempted, 'retry_after_seconds': retry}


async def check_virustotal_file_hash(file_hash, user_consent=False, client=None):
    if user_consent is not True:
        return {'status': 'not_requested', 'reason': 'consent_required', 'stats': None, 'attempted': False}
    if not isinstance(file_hash, str) or not re.fullmatch('[a-fA-F0-9]{64}', file_hash):
        return unavailable('invalid_hash')
    key = provider_settings.virustotal_api_key
    if not key:
        return unavailable('not_configured')
    # Shared context-local HTTPX/httpcore guard suppresses URLs and debug headers.
    token = _sensitive.set(True)
    try:
        if client is None:
            async with httpx.AsyncClient(transport=PublicAsyncHTTPTransport(), trust_env=False, timeout=5, follow_redirects=False) as transport:
                _protect_logs()
                return await _lookup(transport, file_hash.lower(), key)
        _protect_logs()
        return await _lookup(client, file_hash.lower(), key)
    except httpx.TimeoutException:
        return unavailable('timeout', True)
    except httpx.HTTPError:
        return unavailable('network_error', True)
    except (ValueError, TypeError, KeyError, UnicodeError, AttributeError):
        return unavailable('invalid_response', True)
    finally:
        _sensitive.reset(token)


async def _lookup(client, file_hash, key):
    async with client.stream('GET', 'https://www.virustotal.com/api/v3/files/' + file_hash,
        headers={'x-apikey': key, 'Accept': 'application/json'}, timeout=5, follow_redirects=False) as response:
        if response.status_code == 404:
            return {'status': 'not_found', 'reason': 'not_found', 'stats': None, 'attempted': True}
        if response.status_code == 429:
            return unavailable('rate_limited', True, retry_seconds(response.headers.get('Retry-After')))
        if response.status_code != 200:
            return unavailable({401: 'unauthorized', 403: 'forbidden', 503: 'service_unavailable'}.get(response.status_code, 'provider_error'), True)
        body = bytearray()
        async for chunk in response.aiter_bytes():
            body.extend(chunk)
            if len(body) > 1024*1024:
                return unavailable('invalid_response', True)
        data = json.loads(body)['data']
        if data.get('type') != 'file' or str(data.get('id', '')).lower() != file_hash:
            return unavailable('invalid_response', True)
        stats = data['attributes']['last_analysis_stats']
        required = {'malicious', 'suspicious', 'harmless', 'undetected'}
        if not isinstance(stats, dict) or not required <= stats.keys() or any(type(value) is not int or value < 0 for value in stats.values()):
            return unavailable('invalid_response', True)
        if not sum(stats[key] for key in required):
            return unavailable('incomplete_stats', True)
        return {'status': 'reported', 'stats': {key: stats[key] for key in sorted(required)}, 'attempted': True}
