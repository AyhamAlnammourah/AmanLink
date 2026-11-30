"""Reviewed URL additions retain only numeric features and hashed grouping keys."""
import copy
import hashlib
import re
import math
from urllib.parse import urlsplit


def digest(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def grouping_keys(url):
    from core.link_scanner import _extract_domain
    import idna
    import ipaddress
    parsed = urlsplit(url if '://' in url else 'https://' + url)
    host = (parsed.hostname or '').rstrip('.')
    try:
        host = ipaddress.ip_address(host).compressed
    except ValueError:
        host = idna.encode(host, uts46=True).decode('ascii').lower()
    domain = _extract_domain(host).top_domain_under_public_suffix or host
    keys = [digest('domain:' + domain)]
    if len(parsed.path) > 8 and parsed.path not in ('/index.html', '/index.php'):
        template = re.sub(r'\d+', '#', parsed.path.casefold()) + '?' + '&'.join(sorted(
            field.partition('=')[0].casefold() for field in parsed.query.split('&') if field))
        keys.append(digest('template:' + template))
    return keys


def regroup(rows):
    parents = {}

    def root(key):
        parents.setdefault(key, key)
        while parents[key] != key:
            parents[key] = parents[parents[key]]
            key = parents[key]
        return key

    for row in rows:
        first = root(row['group_keys'][0])
        for key in row['group_keys'][1:]:
            other = root(key)
            parents[max(first, other)] = min(first, other)
            first = root(first)
    for row in rows:
        row['group'] = root(row['group_keys'][0])


def review_base(cohort):
    """Accept only persistable typed metadata, never echo unknown input fields."""
    from core.local_model import FEATURE_NAMES, FEATURE_VERSION
    allowed = {'schema', 'feature_version', 'feature_names', 'provenance', 'rows', 'reviews', 'limitations', 'resource_metrics'}
    if not isinstance(cohort, dict) or set(cohort) - allowed or cohort.get('feature_version') != FEATURE_VERSION or cohort.get('feature_names') != list(FEATURE_NAMES):
        raise ValueError('cohort_metadata')
    provenance = cohort['provenance']
    if set(provenance) - {'kind', 'source', 'license', 'archive_sha256'} or provenance.get('kind') not in ('real', 'synthetic', 'mixed'):
        raise ValueError('cohort_provenance')
    for key in ('source', 'license'):
        if not isinstance(provenance.get(key), str) or not re.fullmatch(r'[A-Za-z0-9._+-]{1,100}', provenance[key]):
            raise ValueError('cohort_provenance')
    if 'archive_sha256' in provenance and not re.fullmatch(r'[a-f0-9]{64}', provenance['archive_sha256']):
        raise ValueError('cohort_provenance')
    rows = cohort['rows']
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
        raise ValueError('cohort_size')
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'vector', 'label', 'group', 'group_keys', 'sample_id', 'baseline_verdict'}:
            raise ValueError('cohort_columns')
        if type(row['label']) is not int or row['label'] not in (0, 1) or row['baseline_verdict'] not in (None, 'no_warning', 'use_caution', 'potential_threat'):
            raise ValueError('cohort_labels')
        if not isinstance(row['vector'], list) or len(row['vector']) != len(FEATURE_NAMES) or any(type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 30 for v in row['vector']):
            raise ValueError('cohort_features')
        if not isinstance(row['group_keys'], list) or not 1 <= len(row['group_keys']) <= 2:
            raise ValueError('cohort_groups')
        if any(not isinstance(v, str) or not re.fullmatch(r'[a-f0-9]{64}', v) for v in [row['group'], row['sample_id'], *row['group_keys']]):
            raise ValueError('cohort_groups')
    reviews = cohort.get('reviews', [])
    if not isinstance(reviews, list) or len(reviews) > len(rows):
        raise ValueError('cohort_reviews')
    for item in reviews:
        if not isinstance(item, dict) or set(item) != {'sample_id', 'label', 'kind', 'source_id', 'reviewer_id', 'reason', 'language'}:
            raise ValueError('cohort_reviews')
        if any(not isinstance(item[k], str) or not re.fullmatch(r'[A-Za-z0-9._-]{1,80}', item[k]) for k in ('source_id', 'reviewer_id')):
            raise ValueError('cohort_reviews')
        if not re.fullmatch(r'[a-f0-9]{64}', item['sample_id']) or type(item['label']) is not int or item['label'] not in (0, 1) or item['kind'] not in ('real', 'synthetic') or item['reason'] not in ('published_label', 'verified_observation', 'authored_regression') or item['language'] not in ('ar', 'en', 'mixed', 'und'):
            raise ValueError('cohort_reviews')
    # Descriptions and old resource reports are not copied from imported cohorts.
    return {key: copy.deepcopy(cohort[key]) for key in
        ('schema', 'feature_version', 'feature_names', 'provenance', 'rows', 'reviews') if key in cohort}


def add_reviewed_url(cohort, value, *, label, kind, source, reviewer, reason, reviewed, rights, language='und'):
    from core.link_scanner import scan_link
    from core.local_model import features
    if reviewed is not True or rights is not True:
        raise ValueError('review_and_rights_required')
    if language not in ('ar', 'en', 'mixed', 'und'):
        raise ValueError('review_language')
    if not isinstance(cohort, dict) or cohort.get('schema') != 'amanlink-url-feature-cohort-v2':
        raise ValueError('rebuild_base_with_group_keys')
    if type(label) is not int or label not in (0, 1) or kind not in ('real', 'synthetic'):
        raise ValueError('review_label')
    if reason not in ('published_label', 'verified_observation', 'authored_regression'):
        raise ValueError('review_reason')
    if kind == 'real' and reason == 'authored_regression' or kind == 'synthetic' and reason != 'authored_regression':
        raise ValueError('review_kind')
    if any(not isinstance(v, str) or not re.fullmatch(r'[A-Za-z0-9._-]{1,80}', v) for v in (source, reviewer)):
        raise ValueError('review_metadata_ids')
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 2000:
        raise ValueError('url_size')
    value = value.strip()
    checked = scan_link(value)
    if not checked['details'].get('input_valid'):
        raise ValueError('invalid_url')
    sample_id = digest(value)
    if any(row.get('sample_id') == sample_id for row in cohort['rows']):
        raise ValueError('duplicate_or_conflicting_label')
    if len(cohort['rows']) >= 10000:
        raise ValueError('cohort_limit')
    result = review_base(cohort)
    result['rows'].append({'vector': features(value), 'label': label, 'group': '',
        'sample_id': sample_id, 'group_keys': grouping_keys(value), 'baseline_verdict': checked['threat_level']})
    regroup(result['rows'])
    result.setdefault('reviews', []).append({'sample_id': sample_id, 'label': label, 'kind': kind,
        'source_id': source, 'reviewer_id': reviewer, 'reason': reason, 'language': language})
    result['provenance']['kind'] = kind if kind == result['provenance']['kind'] else 'mixed'
    result['provenance']['source'] = 'reviewed-derived-cohort'
    return result
