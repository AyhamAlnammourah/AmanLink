"""Read-only, consented VirusTotal domain and IP records."""
import asyncio
from datetime import datetime
from urllib.parse import quote
from zoneinfo import ZoneInfo

import httpx

from config import provider_settings
from core.public_http import PublicAsyncHTTPTransport
from external.response_limits import ProviderResponseTooLarge, read_provider_json

COUNTS = ('malicious', 'suspicious', 'harmless', 'undetected', 'timeout')
MAX_RESPONSE = 512 * 1024


def project_record(data, kind, value):
    expected_type = 'domain' if kind == 'domains' else 'ip_address'
    if data.get('type') != expected_type or data.get('id') != value:
        return {'status': 'inconclusive'}
    attributes = data['attributes']
    counts = attributes.get('last_analysis_stats', {})
    if not isinstance(counts, dict):
        counts = {}
    counts = {key: counts[key] for key in COUNTS if type(counts.get(key)) is int and 0 <= counts[key] <= 1000000}
    complete = all(key in counts for key in COUNTS[:4]) and sum(counts[key] for key in COUNTS[:4]) > 0
    record = {'status': 'completed' if complete else 'inconclusive', 'source': 'VirusTotal'}
    if complete:
        record['vendor_counts'] = counts
    stamp = attributes.get('last_analysis_date')
    if type(stamp) is int and 0 < stamp < 4102444800:
        record['analysis_time'] = datetime.fromtimestamp(stamp, ZoneInfo('Asia/Amman')).isoformat(timespec='seconds')
    if kind == 'ip_addresses':
        asn, owner, country = (attributes.get(key) for key in ('asn', 'as_owner', 'country'))
        record['network'] = {
            'asn': asn if type(asn) is int and 0 < asn <= 4294967295 else None,
            'as_owner': owner[:160] if isinstance(owner, str) else None,
            'country': country if isinstance(country, str) and len(country) == 2 and country.isascii()
            and country.isalpha() else None,
        }
    return record


async def lookup_record(kind, value, consent=False):
    if consent is not True:
        return {'status': 'not_requested'}
    if kind not in {'domains', 'ip_addresses'}:
        return {'status': 'not_applicable'}
    key = provider_settings.virustotal_api_key
    if not key:
        return {'status': 'not_configured', 'source': 'VirusTotal'}
    try:
        async with asyncio.timeout(8), httpx.AsyncClient(transport=PublicAsyncHTTPTransport(), trust_env=False, timeout=6) as client:
            async with client.stream('GET', f'https://www.virustotal.com/api/v3/{kind}/{quote(value, safe="")}',
                                     headers={'x-apikey': key}) as response:
                if response.status_code == 404:
                    return {'status': 'not_found', 'source': 'VirusTotal'}
                response.raise_for_status()
                payload = await read_provider_json(response, MAX_RESPONSE)
        return project_record(payload['data'], kind, value)
    except ProviderResponseTooLarge:
        return {'status': 'inconclusive', 'source': 'VirusTotal'}
    except (httpx.HTTPError, TimeoutError, ValueError, TypeError, AttributeError, KeyError, RecursionError):
        return {'status': 'unavailable', 'source': 'VirusTotal'}
