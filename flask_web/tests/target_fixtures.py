"""Small simulated engine reports for Flask route tests."""


def target_report(kind='url', verdict='use_caution', evidence=None):
    is_ip = kind in ('ipv4', 'ipv6')
    host = {'ipv4': '192.0.2.1', 'ipv6': '2001:db8::1'}.get(kind, 'example.org')
    return {
        'input_type': kind,
        'target': {'host': host, 'registered_domain': None if is_ip else 'example.org',
                   'scheme': 'https' if kind == 'url' else None, 'port': None, 'query_parameters': 0,
                   'credentials_present': False},
        'redirect_chain': {'status': 'not_applicable' if is_ip else 'not_requested', 'hops': []},
        'url_analysis': {'status': 'not_applicable' if is_ip else 'completed' if verdict else 'inconclusive',
                         'verdict': None if is_ip else verdict, 'evidence': evidence or [],
                         'reputation': {'status': 'not_requested'}},
        'domain_info': {key: {'status': 'not_applicable' if is_ip else 'not_requested'}
                        for key in ('dns', 'registration', 'reputation')},
        'ip_info': {'status': 'completed' if is_ip else 'not_requested', 'open_ports': {'status': 'not_supported'},
                    'addresses': [{'address': host, 'scope': 'special_use', 'reverse_dns': {'status': 'not_applicable'},
                                   'reputation': {'status': 'not_applicable'}}] if is_ip else []},
    }
