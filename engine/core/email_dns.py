"""Optional live DNS policy discovery. Does not authenticate an email."""
import re
from core.email_auth import organizational


def _txt(resolver, name):
    import dns.exception
    import dns.resolver
    try:
        answer = resolver.resolve(name + '.', 'TXT', lifetime=5, search=False)
        return 'ok', [b''.join(row.strings).decode('utf-8', errors='replace') for row in answer]
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
        return 'absent', []
    except dns.exception.DNSException:
        return 'unavailable', []


def lookup_policy(from_domain, resolver=None):
    try:
        import dns.resolver
        resolver = resolver or dns.resolver.Resolver()
        resolver.timeout = 5
        resolver.lifetime = 5
        state, records = _txt(resolver, from_domain)
        spf = [record for record in records if re.match(r'^v=spf1(?:\s|$)', record, re.I)]
        result = {'basis': 'verified_by_us', 'spf': {'status': state if state != 'ok' else ('present' if len(spf) == 1 else 'invalid' if spf else 'absent'),
                  'present': bool(spf), 'domain': from_domain}, 'dmarc': {}}
        target = from_domain
        state, records = _txt(resolver, '_dmarc.' + target)
        policies = [record for record in records if re.match(r'^v=DMARC1(?:\s*;|$)', record, re.I)]
        parent = organizational(from_domain)
        if state in ('ok', 'absent') and not policies and parent and parent != from_domain:
            target = parent
            state, records = _txt(resolver, '_dmarc.' + target)
            policies = [record for record in records if re.match(r'^v=DMARC1(?:\s*;|$)', record, re.I)]
        status = state if state != 'ok' else 'absent'
        info = {'status': status, 'present': bool(policies), 'domain': target, 'policy': None,
                'aspf': None, 'adkim': None}
        if policies:
            tags = {}
            valid = len(policies) == 1
            for field in policies[0].split(';'):
                if not field.strip():
                    continue
                key, sep, value = field.strip().partition('=')
                key, value = key.strip().lower(), value.strip()
                if not sep or key in tags:
                    valid = False
                tags[key] = value
            valid = valid and tags.get('v') == 'DMARC1' and tags.get('p') in ('none', 'quarantine', 'reject')
            valid = valid and all(tags.get(key, 'r') in ('r', 's') for key in ('aspf', 'adkim'))
            valid = valid and tags.get('sp', tags.get('p')) in ('none', 'quarantine', 'reject')
            info['status'] = 'present' if valid else 'invalid'
            if valid:
                info.update(policy=tags.get('sp', tags['p']) if target != from_domain else tags['p'],
                            aspf=tags.get('aspf', 'r'), adkim=tags.get('adkim', 'r'))
        result['dmarc'] = info
        return result
    except (ImportError, OSError):
        return {'basis': 'verified_by_us', 'spf': {'status': 'unavailable'}, 'dmarc': {'status': 'unavailable'}}
