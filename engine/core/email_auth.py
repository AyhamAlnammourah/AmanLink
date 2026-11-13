"""Untrusted RFC 8601 assertions and identifier alignment, not authentication."""
import re
import ipaddress
from email.utils import parseaddr
from tldextract import TLDExtract

_suffix = TLDExtract(suffix_list_urls=(), cache_dir=None)


def domain(value):
    value = str(value or '').strip().strip('<>')
    if value.count('@') > 1:
        return None
    value = value.rsplit('@', 1)[-1].rstrip('.')
    try:
        value = value.encode('idna').decode('ascii').lower()
    except UnicodeError:
        return None
    if len(value) > 253 or not re.fullmatch(r'[a-z0-9.-]+', value):
        return None
    if any(not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', p) for p in value.split('.')):
        return None
    try:
        ipaddress.ip_address(value)
    except ValueError:
        return value if '.' in value else None
    return None


def organizational(value):
    parts = _suffix(value or '')
    return parts.domain + '.' + parts.suffix if parts.domain and parts.suffix else None


def aligned(left, right, mode='relaxed'):
    left, right = domain(left), domain(right)
    if not left or not right:
        return None
    if left == right:
        return True
    if mode == 'strict':
        return False
    a, b = organizational(left), organizational(right)
    return a == b if a and b else None


def segments(value):
    """Split semicolons outside quoted strings/comments; strip nested CFWS comments."""
    parts, current, depth, quoted, escaped = [], [], 0, False, False
    for char in str(value):
        if escaped:
            if not depth:
                current.append(char)
            escaped = False
            continue
        if char == '\\':
            escaped = True
            if not depth:
                current.append(char)
        elif depth:
            if char == '(':
                depth += 1
            elif char == ')':
                depth -= 1
                if not depth:
                    current.append(' ')
        elif char == '"':
            quoted = not quoted
            current.append(char)
        elif char == '(' and not quoted:
            depth = 1
        elif char == ';' and not quoted:
            parts.append(''.join(current).strip())
            current = []
        else:
            current.append(char)
    parts.append(''.join(current).strip())
    return parts, bool(depth or quoted or escaped)


def parse_results(value, from_domain, null_path=False):
    parts, malformed = segments(value)
    result = {'authserv_id': parts[0], 'trusted': False, 'methods': [], 'malformed': malformed,
              'basis': 'reported_by_receiving_server'}
    for part in parts[1:]:
        match = re.match(r'^(spf|dkim|dmarc)(?:/\d+)?\s*=\s*([a-z]+)\b', part, re.I)
        if not match:
            continue
        method, outcome = (v.lower() for v in match.groups())
        allowed = {'pass', 'fail', 'none', 'temperror', 'permerror'}
        allowed |= {'softfail', 'neutral'} if method == 'spf' else {'neutral', 'policy'} if method == 'dkim' else set()
        if outcome not in allowed:
            result['malformed'] = malformed = True
        properties = {}
        for key, quoted, plain in re.findall(r'\b(smtp\.mailfrom|smtp\.helo|header\.d|header\.from|header\.i)\s*=\s*(?:"([^"\\]*(?:\\.[^"\\]*)*)"|([^\s;]+))', part, re.I):
            if key.lower() in properties:
                result['malformed'] = malformed = True
            properties[key.lower()] = quoted or plain
        identifier = properties.get('header.d') if method == 'dkim' else properties.get('smtp.mailfrom')
        if method == 'spf' and identifier in (None, '<>', '') and null_path:
            identifier = properties.get('smtp.helo')
        row = {'method': method, 'result': outcome, 'properties': properties,
               'authenticated_domain': domain(identifier),
               'alignment': {mode: aligned(identifier, from_domain, mode) for mode in ('relaxed', 'strict')}}
        result['methods'].append(row)
    for method in ('spf', 'dmarc'):
        if sum(row['method'] == method for row in result['methods']) > 1:
            result['malformed'] = malformed = True
    # No pass may be assembled across headers or across different receivers.
    for mode in ('relaxed', 'strict'):
        methods = [row for row in result['methods'] if row['method'] in ('spf', 'dkim')]
        passes = [row for row in methods if row['result'] == 'pass']
        good = any(row['alignment'][mode] is True for row in passes)
        unknown = any(row['alignment'][mode] is None for row in passes) or any(
            row['result'] in ('temperror', 'permerror', 'none', 'neutral') for row in methods)
        result['aligned_pass_' + mode] = True if good and not malformed else (None if unknown or not methods or malformed else False)
    return result


def mailbox(value):
    name, address = parseaddr(str(value or ''))
    return {'display_name': name, 'address': address, 'domain': domain(address) if '@' in address else None}
