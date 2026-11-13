"""Offline rule configuration and scoped official-entity reference data."""
import copy
import hashlib
import json
import re
import unicodedata
from contextvars import ContextVar
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / 'data'
entity_context = ContextVar('official_entities', default=None)


@lru_cache(maxsize=1)
def load_rules():
    return json.loads((DATA / 'link_rules.json').read_text(encoding='utf-8'))


def rules_config(override=None):
    config = copy.deepcopy(load_rules() if override is None else override)
    if not (0 < config['thresholds']['use_caution'] < config['thresholds']['potential_threat']):
        raise ValueError('invalid thresholds')
    if any(type(value) not in (int, float) or value < 0 or value > 100 for value in config['weights'].values()):
        raise ValueError('invalid weights')
    if any(type(value) is not int or value < 1 for value in config['limits'].values()):
        raise ValueError('invalid limits')
    for key in ('shorteners', 'suspicious_tlds', 'keywords'):
        if not isinstance(config[key], list) or any(not isinstance(value, str) for value in config[key]):
            raise ValueError('invalid list')
    return config


def validate_entities(items):
    if not isinstance(items, list) or len(items) > 64:
        raise ValueError('invalid entities')
    output = []
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get('name'), str) or not 1 <= len(item['name']) <= 100:
            raise ValueError('invalid entity')
        domains = item.get('official_domains')
        if not isinstance(domains, list) or not 1 <= len(domains) <= 20:
            raise ValueError('invalid domains')
        domains = [value.lower().rstrip('.') if isinstance(value, str) else '' for value in domains]
        if any(len(value) > 253 or not re.fullmatch(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9-]{2,63}', value) for value in domains):
            raise ValueError('invalid domains')
        aliases = item.get('aliases', [])
        if not isinstance(aliases, list) or len(aliases) > 20 or any(not isinstance(value, str) or not 2 <= len(value) <= 100 for value in aliases):
            raise ValueError('invalid aliases')
        if not isinstance(item.get('verified_at'), str) or not item['verified_at']:
            raise ValueError('unverified entity')
        source = item.get('source', 'official_entities verified record')
        phones = item.get('official_phones', [])
        if not isinstance(phones, list) or len(phones) > 20 or any(not isinstance(phone, str) or not re.fullmatch(r'\+?[0-9]{3,15}', phone) for phone in phones):
            raise ValueError('invalid official phones')
        if not isinstance(source, str) or len(source) > 500:
            raise ValueError('invalid source')
        output.append({'name': item['name'], 'official_domains': domains, 'aliases': aliases,
                       'source': source, 'verified_at': item['verified_at'], 'official_phones': phones})
    return output


def reference_entities(config, supplied=None):
    context = entity_context.get() if supplied is None else {'status': 'provided', 'entities': supplied}
    bundled = validate_entities(config['official_entities'])
    extra = validate_entities(context['entities']) if context else []
    merged = {item['name'].casefold(): item for item in bundled}
    merged.update({item['name'].casefold(): item for item in extra})
    return list(merged.values()), context['status'] if context else 'bundled_reference'


@lru_cache(maxsize=1)
def confusables():
    raw = (DATA / 'confusables.txt').read_bytes()
    metadata = json.loads((DATA / 'confusables.provenance.json').read_text(encoding='utf-8'))
    if hashlib.sha256(raw).hexdigest() != metadata['sha256']:
        raise ValueError('confusables checksum mismatch')
    mapping = {}
    for line in raw.decode('utf-8').splitlines():
        line = line.split('#', 1)[0].strip()
        if not line:
            continue
        parts = line.split(';')
        source = ''.join(chr(int(code, 16)) for code in parts[0].split())
        target = ''.join(chr(int(code, 16)) for code in parts[1].split())
        mapping[source] = target
    return mapping


def skeleton(value):
    mapping = confusables()
    text = unicodedata.normalize('NFD', value.casefold())
    return unicodedata.normalize('NFD', ''.join(mapping.get(char, char) for char in text)).casefold()


def edit_distance(left, right):
    row = list(range(len(right) + 1))
    for index, a in enumerate(left, 1):
        next_row = [index]
        for offset, b in enumerate(right, 1):
            next_row.append(min(next_row[-1] + 1, row[offset] + 1, row[offset - 1] + (a != b)))
        row = next_row
    return row[-1]


def scripts(value):
    # Informational script families only; no complete Unicode Script_Extensions claim.
    found = set()
    for char in value:
        name = unicodedata.name(char, '')
        if char.isalpha():
            found.add(next((script for script in ('LATIN', 'CYRILLIC', 'GREEK', 'ARABIC', 'HEBREW', 'HIRAGANA', 'KATAKANA', 'HANGUL', 'CJK') if script in name), 'OTHER'))
    return sorted(found)
