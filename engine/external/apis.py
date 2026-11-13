"""
AmanLink Engine - External API Integrations

All external API calls are wrapped behind consent gates.
These functions are ONLY called when userConsent=true in the request.
"""
import httpx
from core.public_http import PublicAsyncHTTPTransport
import re
import json

from config import provider_settings
from core.models import ThreatLevel, Indicator

settings = provider_settings


# ──────────────────────────────────────────────
# Google Safe Browsing API
# ──────────────────────────────────────────────
async def check_safe_browsing(url: str) -> list[Indicator]:
    """Query Google Safe Browsing API for a URL."""
    if not settings.safe_browsing_api_key:
        return [Indicator(
            label="Safe Browsing: Not Configured",
            detail="Google Safe Browsing API key is not set. Configure SAFE_BROWSING_API_KEY in engine/.env",
            severity=ThreatLevel.USE_CAUTION,
        )]

    api_url = f"https://safebrowsing.googleapis.com/v4/threatMatches:find?key={settings.safe_browsing_api_key}"
    payload = {
        "client": {"clientId": "amanlink", "clientVersion": "1.0"},
        "threatInfo": {
            "threatTypes": [
                "MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE",
                "POTENTIALLY_HARMFUL_APPLICATION", "THREAT_TYPE_UNSPECIFIED",
            ],
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url}],
        },
    }

    try:
        async with httpx.AsyncClient(transport=PublicAsyncHTTPTransport(), trust_env=False, timeout=10) as client:
            resp = await client.post(api_url, json=payload)
            resp.raise_for_status()
            data = resp.json()

        matches = data.get("matches", [])
        if matches:
            threat_types = [m.get("threatType", "UNKNOWN") for m in matches]
            return [Indicator(
                label=f"Safe Browsing Flagged: {', '.join(threat_types)}",
                detail=f"Google Safe Browsing has flagged this URL as: {', '.join(threat_types)}. This is a confirmed threat.",
                severity=ThreatLevel.POTENTIAL_THREAT,
            )]
        else:
            return [Indicator(
                label="Safe Browsing: Clean",
                detail="Google Safe Browsing found no threats for this URL.",
                severity=ThreatLevel.NO_WARNING,
            )]
    except Exception as e:
        return [Indicator(
            label="Safe Browsing: Error",
            detail="Safe Browsing could not complete this check. Verify the service configuration and try again.",
            severity=ThreatLevel.USE_CAUTION,
        )]


# ──────────────────────────────────────────────
# VirusTotal API
# ──────────────────────────────────────────────
async def check_virustotal_url(url: str) -> list[Indicator]:
    """Query VirusTotal for a URL report."""
    if not settings.virustotal_api_key:
        return [Indicator(
            label="VirusTotal: Not Configured",
            detail="VirusTotal API key is not set. Configure VIRUSTOTAL_API_KEY in engine/.env",
            severity=ThreatLevel.USE_CAUTION,
        )]

    headers = {"x-apikey": settings.virustotal_api_key}
    try:
        async with httpx.AsyncClient(transport=PublicAsyncHTTPTransport(), trust_env=False, timeout=15) as client:
            # Submit URL for analysis
            resp = await client.post(
                "https://www.virustotal.com/api/v3/urls",
                headers=headers,
                data={"url": url},
            )
            resp.raise_for_status()
            data = resp.json()

        analysis_id = data.get("data", {}).get("id", "")
        if not analysis_id:
            return [Indicator(
                label="VirusTotal: No Analysis Available",
                detail="VirusTotal did not return an analysis ID for this URL.",
                severity=ThreatLevel.USE_CAUTION,
            )]

        # Get the analysis report
        async with httpx.AsyncClient(transport=PublicAsyncHTTPTransport(), trust_env=False, timeout=15) as client:
            resp = await client.get(
                f"https://www.virustotal.com/api/v3/analyses/{analysis_id}",
                headers=headers,
            )
            resp.raise_for_status()
            report = resp.json()

        if report.get('data', {}).get('attributes', {}).get('status') != 'completed':
            return [Indicator(label='VirusTotal: Analysis Pending', detail='VirusTotal has not completed the analysis. No clean verdict is available yet.', severity=ThreatLevel.USE_CAUTION)]

        stats = report.get("data", {}).get("attributes", {}).get("stats", {})
        malicious = stats.get("malicious", 0)
        suspicious = stats.get("suspicious", 0)
        harmless = stats.get("harmless", 0)
        undetected = stats.get("undetected", 0)

        if malicious > 0:
            return [Indicator(
                label=f"VirusTotal: {malicious} Engine(s) Flagged Malicious",
                detail=f"{malicious} security vendors flagged this URL as malicious. {suspicious} flagged as suspicious. This is a confirmed threat.",
                severity=ThreatLevel.POTENTIAL_THREAT,
            )]
        elif suspicious > 0:
            return [Indicator(
                label=f"VirusTotal: {suspicious} Engine(s) Flagged Suspicious",
                detail=f"{suspicious} security vendors flagged this URL as suspicious. {malicious} flagged as malicious.",
                severity=ThreatLevel.USE_CAUTION,
            )]
        else:
            return [Indicator(
                label=f"VirusTotal: Clean ({harmless + undetected} engines)",
                detail=f"No security vendors flagged this URL. {harmless} rated it harmless, {undetected} undetected.",
                severity=ThreatLevel.NO_WARNING,
            )]
    except Exception as e:
        return [Indicator(
            label="VirusTotal: Error",
            detail="VirusTotal could not complete this check. Verify the service configuration and try again.",
            severity=ThreatLevel.USE_CAUTION,
        )]


from external.file_reputation import check_virustotal_file_hash


# ──────────────────────────────────────────────
# Google Gemini API (for SMS social engineering detection)
# ──────────────────────────────────────────────
from external.gemini_messages import check_gemini_sms


# ──────────────────────────────────────────────
# HaveIBeenPwned API (for data breach checks)
# ──────────────────────────────────────────────
from external.hibp import check_hibp  # Re-export the consent-gated structured integration.
