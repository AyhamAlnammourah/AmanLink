"""Offline reviewed-cohort evaluation. Inputs stay transient; output is metadata only."""
import base64
import hashlib
import io
import json
import re
import time
from collections import defaultdict

VERDICTS = ('no_warning', 'use_caution', 'potential_threat')
MODALITIES = ('link', 'qr_payload', 'message', 'email', 'file', 'image', 'universal_text')


def build_url_feature_cohort(rows, provenance):
    """Persistable numeric metadata; no URLs, tokens, text, hostnames or filenames."""
    from core.model_training import grouped_rows
    from core.local_model import FEATURE_NAMES, FEATURE_VERSION
    from core.link_scanner import scan_link
    from core.url_review import grouping_keys, digest, regroup
    prepared = grouped_rows(rows)
    output = []
    for url, label, vector, group in prepared:
        baseline = scan_link(url)
        output.append({'vector': vector, 'label': label, 'group': group, 'sample_id': digest(url),
            'group_keys': grouping_keys(url),
            'baseline_verdict': baseline['threat_level'] if baseline['details'].get('verdict_available') else None})
    regroup(output)
    return {'schema': 'amanlink-url-feature-cohort-v2', 'feature_version': FEATURE_VERSION,
        'feature_names': list(FEATURE_NAMES), 'provenance': provenance, 'rows': output,
        'limitations': {'en': 'Derived numeric URL features only. Labels are inherited from the public corpus; no message, file or image accuracy is established.',
                       'ar': 'سمات رقمية مشتقة من الروابط فقط. الوسوم من المجموعة العامة؛ لم تثبت دقة الرسائل أو الملفات أو الصور.'}}


def inspect_case(row):
    mode, value = row['modality'], row['value']
    if mode == 'universal_text':
        from core.universal_probe import text_facts
        facts = text_facts(value)
        if facts['route'] == 'ambiguous':
            return None
        if facts['route'] == 'target':
            from core.target_analyzer import parse_target
            if parse_target(value).kind in ('ipv4', 'ipv6'):
                return None
        mode = 'message' if facts['route'] == 'message' else 'link'
    if mode == 'link':
        from core.link_scanner import scan_link
        return scan_link(value)
    if mode == 'qr_payload':
        from core.qr_payload import analyze_qr_payload
        return analyze_qr_payload(value)
    if mode == 'message':
        from core.message_analyzer import analyze_message
        return analyze_message(value)
    raw = base64.b64decode(value, validate=True)
    if not 0 < len(raw) <= 1024 * 1024:
        raise ValueError('case_size')
    if mode == 'email':
        from core.email_scanner import scan_email
        return scan_email(raw, dns_consent=False)
    if mode == 'file':
        from core.file_scanner import scan_stream
        return scan_stream(io.BytesIO(raw), row['filename'])
    from core.image_privacy import inspect_image
    inspect_image(raw)
    # Successful privacy inspection is an observation, never a malware verdict.
    return {'details': {'analysis_status': 'observation'}}


def evaluate_quality(payload):
    from core.evaluation import binary_metrics
    from core.provenance import analysis_provenance
    rows = payload.get('samples')
    if not isinstance(rows, list) or not 2 <= len(rows) <= 2000:
        raise ValueError('case_count')
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'modality', 'value', 'label', 'kind', 'source', 'language', 'group', 'filename'}:
            raise ValueError('case_columns')
        if row['modality'] not in MODALITIES or row['label'] not in (*VERDICTS, 'observation') or row['kind'] not in ('real', 'synthetic'):
            raise ValueError('case_labels')
        if row['language'] not in ('ar', 'en', 'mixed', 'und'):
            raise ValueError('case_language')
        if any(not isinstance(row[k], str) or not re.fullmatch(r'[A-Za-z0-9._-]{1,100}', row[k]) for k in ('source', 'group')):
            raise ValueError('case_provenance')
        if not isinstance(row['value'], str) or not 0 < len(row['value']) <= 1400000 or not isinstance(row['filename'], str) or len(row['filename']) > 128:
            raise ValueError('case_size')
    groups = defaultdict(list)
    errors = []
    start = time.perf_counter()
    for number, row in enumerate(rows, 1):
        try:
            result = inspect_case(row)
            details = result.get('details', {}) if result else {}
            state = details.get('analysis_status', 'ok')
            predicted = result.get('threat_level') if result else None
            if state != 'ok' or details.get('verdict_available') is False or predicted not in VERDICTS:
                predicted = None
        except Exception:
            predicted, state = None, 'unavailable'
        key = (row['kind'], row['modality'], row['language'])
        groups[key].append((row['label'], predicted, state, row['group']))
        if predicted is not None and predicted != row['label'] and len(errors) < 100:
            errors.append({'row': number, 'expected': row['label'], 'predicted': predicted})
    reports = []
    for (kind, mode, language), members in sorted(groups.items()):
        scored = [(truth, pred) for truth, pred, _, _ in members if pred is not None and truth in VERDICTS]
        reports.append({'kind': kind, 'modality': mode, 'language': language, 'count': len(members),
            'independent_groups': len({group for *_, group in members}), 'scored': len(scored),
            'abstained': sum(pred is None for _, pred, _, _ in members),
            'observations': sum(state == 'observation' for _, _, state, _ in members),
            'any_warning': binary_metrics([truth != 'no_warning' for truth, _ in scored],
                                          [pred != 'no_warning' for _, pred in scored]),
            'potential_threat': binary_metrics([truth == 'potential_threat' for truth, _ in scored],
                                               [pred == 'potential_threat' for _, pred in scored])})
    return {'schema': 'amanlink-scan-quality-v1', 'sample_count': len(rows),
        'analysis': analysis_provenance(),
        'cohort_sha256': hashlib.sha256(json.dumps(rows, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
        'groups': reports, 'errors': errors, 'elapsed_seconds': round(time.perf_counter() - start, 3),
        'external_apis_used': [], 'release_approved': False,
        'limitations': {'en': 'Development evaluation only. URL wrappers do not measure message fraud or image decoding accuracy. No model is activated.',
                       'ar': 'تقييم تطويري فقط. لا تقيس أغلفة الروابط دقة كشف احتيال الرسائل أو فك الصور. لم يُفعّل أي نموذج.'}}
