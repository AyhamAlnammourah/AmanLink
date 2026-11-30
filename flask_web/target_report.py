"""Presentation of observed values without inferring missing check results."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

RATINGS = ('malicious', 'suspicious', 'harmless', 'undetected')
ALL_RATINGS = ('malicious', 'suspicious', 'harmless', 'undetected', 'timeout')
AMMAN_TZ = ZoneInfo('Asia/Amman')

AR_MONTHS = (
    '', 'يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
    'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر',
)
EN_MONTHS = (
    '', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
    'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
)


def provider_ratio(report):
    if not isinstance(report, dict) or report.get('status') not in {'reported', 'completed'}:
        return None
    stats = report.get('vendor_counts')
    if not isinstance(stats, dict) or any(type(stats.get(key)) is not int or stats[key] < 0 for key in RATINGS):
        return None
    total = sum(stats[key] for key in RATINGS)
    if not total:
        return None
    return {'flagged': stats['malicious'] + stats['suspicious'], 'total': total}


def vendor_breakdown(report):
    """Return validated per-category vendor counts and percentages without inventing missing counts."""
    if not isinstance(report, dict) or report.get('status') not in {'reported', 'completed'}:
        return None
    stats = report.get('vendor_counts')
    if not isinstance(stats, dict) or any(type(stats.get(key)) is not int or stats[key] < 0 for key in RATINGS):
        return None
    total_all = sum(stats[key] for key in ALL_RATINGS if type(stats.get(key)) is int and stats[key] >= 0)
    if not total_all:
        return None
    rows = []
    for key in ALL_RATINGS:
        count = stats.get(key)
        if type(count) is int and count >= 0:
            pct = round((count / total_all) * 100, 1) if count else 0.0
            rows.append({'key': key, 'count': count, 'pct': pct})
    return {'total_all': total_all, 'rows': rows}


def format_timestamp(value, locale='ar'):
    """Format ISO-8601 or OpenSSL GMT timestamps into Asia/Amman while preserving the raw string."""
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    parsed = None
    try:
        parsed = datetime.fromisoformat(raw.replace('Z', '+00:00'))
    except ValueError:
        for fmt in ('%b %d %H:%M:%S %Y %Z', '%b  %d %H:%M:%S %Y %Z', '%b %d %H:%M:%S %Y'):
            try:
                parsed = datetime.strptime(raw, fmt)
                break
            except ValueError:
                continue
        if parsed is not None and parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
    if parsed is None:
        return {'formatted': raw, 'original': raw}
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    local = parsed.astimezone(AMMAN_TZ)
    midnight = local.hour == 0 and local.minute == 0 and local.second == 0 and 'T' not in raw and ':' not in raw
    if locale == 'ar':
        date_part = f'{local.day} {AR_MONTHS[local.month]} {local.year}'
        if midnight:
            formatted = date_part
        else:
            hour12 = local.hour % 12 or 12
            period = 'ص' if local.hour < 12 else 'م'
            formatted = f'{date_part}، {hour12:02d}:{local.minute:02d} {period} (عمّان)'
    else:
        date_part = f'{EN_MONTHS[local.month]} {local.day}, {local.year}'
        if midnight:
            formatted = date_part
        else:
            formatted = f'{date_part}, {local.strftime("%H:%M")} (Asia/Amman)'
    return {'formatted': formatted, 'original': raw}


def country_flag(code):
    if not isinstance(code, str) or len(code) != 2 or not code.isascii() or not code.isalpha() or code.upper() == 'ZZ':
        return ''
    return ''.join(chr(0x1F1E6 + ord(letter) - ord('A')) for letter in code.upper())


def report_view(result, locale='ar'):
    analysis = result['url_analysis']
    trace = result['redirect_chain']
    assessment = result.get('assessment') or analysis
    providers = analysis.get('reputation', {}).get('providers', {})
    domain = result['domain_info']
    ips = result['ip_info'].get('addresses', [])
    country_by_ip = {}
    for row in ips:
        country = (row.get('reputation', {}).get('network') or {}).get('country')
        if country_flag(country):
            country_by_ip[row['address']] = {'code': country.upper(), 'flag': country_flag(country)}
    hops = [{
        **hop,
        'country': country_by_ip.get(hop.get('connected_ip')),
        'tls_starts_fmt': format_timestamp((hop.get('tls') or {}).get('not_before'), locale),
        'tls_ends_fmt': format_timestamp((hop.get('tls') or {}).get('not_after'), locale),
    } for hop in trace.get('hops', [])]
    defaults = 'not_requested' if result['input_type'] == 'url' else 'not_applicable'
    cards = [
        ('registration', domain['registration']),
        ('dns', domain['dns']),
        ('safe_browsing', providers.get('safe_browsing') or {'status': analysis.get('reputation', {}).get('status', defaults)}),
        ('virustotal', providers.get('virustotal') or {'status': analysis.get('reputation', {}).get('status', defaults)}),
    ]
    reg = domain.get('registration') or {}
    reg_dates = {
        'creation_date': format_timestamp(reg.get('creation_date'), locale),
        'expiration_date': format_timestamp(reg.get('expiration_date'), locale),
    }
    url_vt = providers.get('virustotal') or {}
    url_gsb = providers.get('safe_browsing') or {}
    domain_rep = domain.get('reputation') or {}
    ip_cards = []
    for row in ips:
        rep = row.get('reputation') or {}
        ip_cards.append({
            **row,
            'country_code': ((rep.get('network') or {}).get('country') or '').upper() or None,
            'reputation_breakdown': vendor_breakdown(rep),
            'reputation_ratio': provider_ratio(rep),
            'reputation_time_fmt': format_timestamp(rep.get('analysis_time'), locale),
        })
    return {
        'assessment': assessment,
        'hops': hops,
        'countries': country_by_ip,
        'coverage': [{'key': key, 'check': check, 'ratio': provider_ratio(check)} for key, check in cards],
        'reg_dates': reg_dates,
        'url_vt_ratio': provider_ratio(url_vt),
        'url_vt_breakdown': vendor_breakdown(url_vt),
        'url_gsb': url_gsb,
        'domain_rep_ratio': provider_ratio(domain_rep),
        'domain_rep_breakdown': vendor_breakdown(domain_rep),
        'domain_rep_time_fmt': format_timestamp(domain_rep.get('analysis_time'), locale),
        'ip_cards': ip_cards,
        'reasoning': (result.get('details') or {}).get('reasoning') or {},
    }
