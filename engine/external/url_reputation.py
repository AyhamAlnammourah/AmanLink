"""Consented provider results with explicit completion and validated response schemas."""
import httpx
from config import provider_settings as settings
from core.models import Indicator, ThreatLevel
from core.public_http import PublicAsyncHTTPTransport
from external.response_limits import request_provider_json


class ProviderFindings(list):
    def __init__(self, source, status, attempted, label, detail, severity, *, vendor_counts=None):
        super().__init__([Indicator(label=label, detail=detail, severity=severity)])
        self.coverage = {'source': source, 'status': status, 'attempted': attempted,
                         'completed': status == 'reported', 'requested': True}
        if self.coverage['completed'] and vendor_counts is not None:
            self.coverage['vendor_counts'] = vendor_counts


def unavailable(source, *, attempted, status='unavailable'):
    return ProviderFindings(source, status, attempted, source + ': unavailable',
                            'This reputation check did not complete. Review the reported coverage.', ThreatLevel.USE_CAUTION)


async def check_safe_browsing(url):
    source = 'safe_browsing'
    if not settings.safe_browsing_api_key:
        return unavailable(source, attempted=False, status='not_configured')
    payload = {'client': {'clientId': 'amanlink', 'clientVersion': '1.0'}, 'threatInfo': {
        'threatTypes': ['MALWARE', 'SOCIAL_ENGINEERING', 'UNWANTED_SOFTWARE', 'POTENTIALLY_HARMFUL_APPLICATION'],
        'platformTypes': ['ANY_PLATFORM'], 'threatEntryTypes': ['URL'], 'threatEntries': [{'url': url}]}}
    try:
        async with httpx.AsyncClient(transport=PublicAsyncHTTPTransport(), trust_env=False, timeout=10) as client:
            data = await request_provider_json(client, 'POST',
                'https://safebrowsing.googleapis.com/v4/threatMatches:find',
                params={'key': settings.safe_browsing_api_key}, json=payload, limit=128 * 1024, deadline=10)
        if not isinstance(data, dict) or set(data) - {'matches'}:
            return unavailable(source, attempted=True, status='inconclusive')
        matches = data.get('matches', [])
        if not isinstance(matches, list) or len(matches) > 100 or any(
            not isinstance(item, dict) or not isinstance(item.get('threatType'), str)
            or not 1 <= len(item['threatType']) <= 100 for item in matches):
            return unavailable(source, attempted=True, status='inconclusive')
        return ProviderFindings(source, 'reported', True,
            'Safe Browsing: warning reported' if matches else 'Safe Browsing: no match reported',
            'Google Safe Browsing reported a matching warning. This is attributed guidance.' if matches
            else 'Google Safe Browsing reported no matching warning in this check. This does not guarantee safety.',
            ThreatLevel.POTENTIAL_THREAT if matches else ThreatLevel.NO_WARNING)
    except Exception:
        return unavailable(source, attempted=True)


async def check_virustotal_url(url):
    source = 'virustotal'
    if not settings.virustotal_api_key:
        return unavailable(source, attempted=False, status='not_configured')
    try:
        headers = {'x-apikey': settings.virustotal_api_key}
        async with httpx.AsyncClient(transport=PublicAsyncHTTPTransport(), trust_env=False, timeout=15) as client:
            submitted = await request_provider_json(client, 'POST', 'https://www.virustotal.com/api/v3/urls',
                headers=headers, data={'url': url}, limit=64 * 1024, deadline=10)
            identifier = submitted.get('data', {}).get('id')
            if not isinstance(identifier, str) or not 1 <= len(identifier) <= 200 \
                    or any(char not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' for char in identifier):
                return unavailable(source, attempted=True, status='inconclusive')
            report = await request_provider_json(client, 'GET', 'https://www.virustotal.com/api/v3/analyses/' + identifier,
                headers=headers, limit=1024 * 1024, deadline=12)
        attributes = report.get('data', {}).get('attributes', {})
        if attributes.get('status') in ('queued', 'in-progress'):
            return unavailable(source, attempted=True, status='pending')
        stats = attributes.get('stats')
        required = ('malicious', 'suspicious', 'harmless', 'undetected')
        if attributes.get('status') != 'completed' or not isinstance(stats, dict) \
                or any(type(stats.get(key)) is not int or not 0 <= stats[key] <= 1000000 for key in required) \
                or sum(stats[key] for key in required) == 0:
            return unavailable(source, attempted=True, status='inconclusive')
        severity = ThreatLevel.POTENTIAL_THREAT if stats['malicious'] else ThreatLevel.USE_CAUTION if stats['suspicious'] else ThreatLevel.NO_WARNING
        return ProviderFindings(source, 'reported', True,
            'VirusTotal: warning reported' if severity != ThreatLevel.NO_WARNING else 'VirusTotal: no warning reported',
            'VirusTotal returned completed vendor counts. Vendor reports are guidance and do not establish safety or compromise.',
            severity, vendor_counts={key: stats[key] for key in required})
    except Exception:
        return unavailable(source, attempted=True)
