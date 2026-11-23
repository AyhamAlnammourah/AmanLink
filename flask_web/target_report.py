"""Presentation of observed values without inferring missing check results."""

RATINGS = ('malicious', 'suspicious', 'harmless', 'undetected')


def provider_ratio(report):
    if report.get('status') not in {'reported', 'completed'}:
        return None
    stats = report.get('vendor_counts')
    if not isinstance(stats, dict) or any(type(stats.get(key)) is not int or stats[key] < 0 for key in RATINGS):
        return None
    total = sum(stats[key] for key in RATINGS)
    if not total:
        return None
    return {'flagged': stats['malicious'] + stats['suspicious'], 'total': total}


def country_flag(code):
    if not isinstance(code, str) or len(code) != 2 or not code.isascii() or not code.isalpha() or code.upper() == 'ZZ':
        return ''
    return ''.join(chr(0x1F1E6 + ord(letter) - ord('A')) for letter in code.upper())


def report_view(result):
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
    hops = [{**hop, 'country': country_by_ip.get(hop.get('connected_ip'))} for hop in trace.get('hops', [])]
    defaults = 'not_requested' if result['input_type'] == 'url' else 'not_applicable'
    cards = [(key, providers.get(key) or {'status': analysis.get('reputation', {}).get('status', defaults)})
             for key in ('virustotal', 'safe_browsing')]
    cards += [(key, domain[key]) for key in ('dns', 'registration')]
    return {
        'assessment': assessment, 'hops': hops, 'countries': country_by_ip,
        'coverage': [{'key': key, 'check': check, 'ratio': provider_ratio(check)} for key, check in cards],
    }
