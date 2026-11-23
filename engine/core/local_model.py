"""Compact passive local-model artifacts and bounded deployable features."""
import hashlib
import json
import math
import re
from urllib.parse import urlsplit

FEATURE_NAMES = ('length', 'host_length', 'path_length', 'query_length', 'dots', 'hyphens', 'digits',
                 'at_signs', 'percent', 'slashes', 'subdomains', 'http', 'ip_host', 'punycode',
                 'non_ascii', 'query_fields', 'sensitive_terms', 'pressure_terms', 'arabic_letters',
                 'credential_words')
FEATURE_VERSION = 'compact_url_v1'
SCHEMA = 'amanlink-local-linear-v1'


def features(value):
    if not isinstance(value, str) or not 0 < len(value) <= 10000:
        raise ValueError('Invalid feature input')
    text = value.casefold()
    parsed = urlsplit(value if '://' in value else 'https://' + value)
    host = parsed.hostname or ''
    numbers = (len(value), len(host), len(parsed.path), len(parsed.query), value.count('.'), value.count('-'),
               sum(char.isdigit() for char in value), value.count('@'), value.count('%'), value.count('/'),
               max(0, host.count('.') - 1), int(parsed.scheme == 'http'),
               int(bool(re.fullmatch(r'[\d.]+', host))), int('xn--' in host),
               sum(ord(char) > 127 for char in value), parsed.query.count('&') + bool(parsed.query),
               len(re.findall(r'password|otp|verify|رمز|كلمة', text)),
               len(re.findall(r'urgent|immediate|now|فورا|الآن|عاجل', text)),
               len(re.findall(r'[\u0600-\u06ff]', value)),
               len(re.findall(r'login|signin|account|secure|bank|wallet', text)))
    return [math.log1p(number) for number in numbers]


def artifact_digest(artifact):
    def canonical(value):
        if type(value) in (int, float):
            return {'binary64': float(value).hex()}
        if isinstance(value, list):
            return [canonical(item) for item in value]
        if isinstance(value, dict):
            return {key: canonical(item) for key, item in value.items()}
        return value
    return hashlib.sha256(json.dumps(canonical(artifact), sort_keys=True, ensure_ascii=False,
                                     allow_nan=False, separators=(',', ':')).encode()).hexdigest()


def validate_artifact(artifact):
    if not isinstance(artifact, dict) or len(json.dumps(artifact)) > 5 * 1024 * 1024:
        raise ValueError('Invalid artifact')
    if artifact.get('schema') != SCHEMA or artifact.get('feature_version') != FEATURE_VERSION \
            or artifact.get('feature_names') != list(FEATURE_NAMES) or artifact.get('scope') != 'url':
        raise ValueError('Unsupported artifact schema')
    if set(artifact) != {'schema', 'feature_version', 'feature_names', 'scope', 'means', 'scales', 'coefficients',
                         'intercept', 'threshold', 'provenance', 'calibrated'}:
        raise ValueError('Unsupported artifact fields')
    for key in ('means', 'scales', 'coefficients'):
        values = artifact[key]
        if not isinstance(values, list) or len(values) != len(FEATURE_NAMES):
            raise ValueError('Invalid dimensions')
        if any(type(value) not in (int, float) or not math.isfinite(value) or abs(value) > 1_000_000 for value in values):
            raise ValueError('Invalid coefficients')
    if any(value <= 0 for value in artifact['scales']):
        raise ValueError('Invalid scaling')
    for key in ('intercept', 'threshold'):
        value = artifact[key]
        if type(value) not in (int, float) or not math.isfinite(value) or abs(value) > 1_000_000:
            raise ValueError('Invalid scalar')
    if not 0 < artifact['threshold'] < 1 or artifact['calibrated'] is not False:
        raise ValueError('Unqualified calibration')
    provenance = artifact['provenance']
    if not isinstance(provenance, dict) or set(provenance) != {'dataset_sha256', 'kind', 'license', 'source', 'seed', 'training_count'}:
        raise ValueError('Invalid provenance')
    if not re.fullmatch('[a-f0-9]{64}', str(provenance['dataset_sha256'])) \
            or provenance['kind'] not in ('synthetic', 'real') or type(provenance['seed']) is not int \
            or type(provenance['training_count']) is not int or provenance['training_count'] < 2:
        raise ValueError('Invalid provenance')
    for key in ('source', 'license'):
        if not isinstance(provenance[key], str) or not re.fullmatch(r'[A-Za-z0-9 ._+-]{1,100}', provenance[key]):
            raise ValueError('Invalid provenance token')
    return artifact


def decision_value(artifact, value):
    vector = features(value)
    score = artifact['intercept'] + sum(weight * (item - mean) / scale for item, mean, scale, weight in
        zip(vector, artifact['means'], artifact['scales'], artifact['coefficients']))
    return 1 / (1 + math.exp(-max(-700, min(700, score))))


def infer(payload):
    artifact = validate_artifact(payload['artifact'])
    inputs = payload['inputs']
    if not isinstance(inputs, list) or not 1 <= len(inputs) <= 5:
        raise ValueError('Input count limit')
    positives = sum(decision_value(artifact, value) >= artifact['threshold'] for value in inputs)
    return {'status': 'ok', 'artifact_sha256': artifact_digest(artifact), 'scope': 'url',
            'inputs_analyzed': len(inputs), 'positive_count': positives, 'probability_available': False,
            'dataset_kind': artifact['provenance']['kind']}


def merge_model_result(result, model):
    result['details']['local_model'] = model
    if model.get('status') != 'ok' or not model.get('positive_count'):
        return result
    explanation = {'en': 'The activated local URL model reached its configured warning threshold for an analyzed URL. This is uncalibrated guidance.',
                   'ar': 'بلغ نموذج الروابط المحلي المفعّل عتبة التحذير المضبوطة لرابط محلّل. هذا إرشاد غير معاير.'}
    evidence = {'signal': 'local_model_threshold', 'stage': 'destination', 'kind': 'local_ml',
                'severity': 'potential_threat', 'explanation': explanation,
                'source': 'local_model:' + model['artifact_sha256'], 'start': -1, 'end': -1,
                'label': 'Local URL model warning', 'label_ar': 'تحذير نموذج الروابط المحلي'}
    result.setdefault('evidence', []).append(evidence)
    result['details'].setdefault('evidence', []).append(evidence.copy())
    result['indicators'].append({**evidence, 'detail': explanation['en']})
    result['threat_level'] = 'potential_threat'
    result['summary'], result['summary_ar'] = explanation['en'], explanation['ar']
    return result


def apply_optional_model(result, artifact, inputs):
    from core.resource_limits import ResourceUnavailable, execute
    from core.attack_reasoning import reason_from_evidence
    if artifact is None:
        result['details']['local_model'] = {'status': 'not_configured', 'probability_available': False}
        return result
    if not inputs:
        result['details']['local_model'] = {'status': 'not_applicable', 'scope': 'url', 'probability_available': False}
        return result
    try:
        validate_artifact(artifact)
        outcome = execute('infer_model', {'artifact': artifact, 'inputs': inputs[:5]})
        model = {**outcome.data, 'resource_metrics': outcome.metrics}
    except (ValueError, ResourceUnavailable):
        model = {'status': 'unavailable', 'probability_available': False}
    merge_model_result(result, model)
    result['details']['reasoning'] = reason_from_evidence(result.get('evidence', result['details'].get('evidence', [])))
    return result
