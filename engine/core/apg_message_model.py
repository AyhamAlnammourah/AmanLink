"""Bounded, local inference for the APG synthetic message research model."""
from collections import Counter
from functools import lru_cache
import json
import math
from pathlib import Path
import re
import zlib

from core.local_model import artifact_digest
from core.message_normalization import normalize_with_spans

VERSION = 'apg-synthetic-message-v1'
APG_REVISION = '9e94822ee7b02e418b983d87c9a2a9366e458963'
FEATURE_COUNT = 16384
MAX_TEXT = 10000
MODEL_PATH = Path(__file__).resolve().parents[2] / '.run' / 'apg-message' / 'model.json'
ARABIC = re.compile(r'[\u0621-\u063a\u0641-\u064a]')
EMAIL = re.compile(r'[\w.+-]+@[\w.-]+\.[a-z]{2,63}')


def message_tokens(text):
    from core.message_analyzer import URLS

    normalized, _ = normalize_with_spans(text)
    normalized = EMAIL.sub(' emailtoken ', normalized)
    normalized = URLS.sub(' urltoken ', normalized)
    normalized = re.sub(r'\d+', ' numbertoken ', normalized)
    return tuple(re.findall(r'[^\W_]+', normalized))


def feature_vector(tokens):
    counts = Counter()
    for token in tokens:
        counts['w:' + token] += 1
        padded = ' ' + token + ' '
        for width in (3, 4, 5):
            counts.update('c:' + padded[i:i + width] for i in range(len(padded) - width + 1))
    counts.update('b:' + left + ' ' + right for left, right in zip(tokens, tokens[1:]))
    hashed = Counter()
    for feature, count in counts.items():
        hashed[zlib.crc32(feature.encode('utf-8')) % FEATURE_COUNT] += count
    norm = math.sqrt(sum(count * count for count in hashed.values())) or 1
    return {index: count / norm for index, count in hashed.items()}


def decision_value(artifact, vector):
    coefficients = artifact['coefficients']
    return artifact['intercept'] + math.fsum(coefficients[index] * value for index, value in vector.items())


def validate_artifact(artifact):
    keys = {'version', 'revision', 'coefficients', 'intercept', 'threshold', 'dataset_sha256', 'training_rows'}
    if not isinstance(artifact, dict) or set(artifact) != keys or artifact['version'] != VERSION \
            or artifact['revision'] != APG_REVISION:
        raise ValueError('Unsupported APG model')
    coefficients = artifact['coefficients']
    if not isinstance(coefficients, list) or len(coefficients) != FEATURE_COUNT:
        raise ValueError('Invalid APG model dimensions')
    if any(type(value) not in (int, float) or not -1_000_000 <= value <= 1_000_000
           for value in (*coefficients, artifact['intercept'], artifact['threshold'])):
        raise ValueError('Invalid APG model values')
    if not isinstance(artifact['dataset_sha256'], str) or not re.fullmatch('[a-f0-9]{64}', artifact['dataset_sha256']) \
            or type(artifact['training_rows']) is not int or not 2 <= artifact['training_rows'] <= 11103:
        raise ValueError('Invalid APG model provenance')
    return artifact


@lru_cache(maxsize=2)
def _read_model(path, modified, size):
    if not 0 < size <= 1024 * 1024:
        raise ValueError('Invalid APG model size')
    with path.open('rb') as model_file:
        bundle = json.loads(model_file.read(1024 * 1024 + 1))
    artifact = validate_artifact(bundle['artifact'])
    digest = artifact_digest(artifact)
    if digest != bundle.get('artifact_sha256'):
        raise ValueError('APG model checksum mismatch')
    return artifact, digest


def apply_message_advisory(result, text):
    check = {'status': 'not_applicable', 'version': VERSION, 'dataset_kind': 'synthetic',
             'probability_available': False}
    result['details']['apg_message_model'] = check
    if not isinstance(text, str) or len(text) > MAX_TEXT or not ARABIC.search(text):
        return result
    try:
        stat = MODEL_PATH.stat()
        artifact, digest = _read_model(MODEL_PATH, stat.st_mtime_ns, stat.st_size)
    except FileNotFoundError:
        check['status'] = 'not_configured'
        return result
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        check['status'] = 'unavailable'
        return result
    positive = decision_value(artifact, feature_vector(message_tokens(text))) >= artifact['threshold']
    check.update(status='completed', finding='threshold_reached' if positive else 'below_threshold',
                 artifact_sha256=digest)
    if positive:
        evidence = {'signal': 'apg_message_advisory', 'kind': 'local_ml', 'source': 'APG · ' + VERSION,
                    'label': 'Supplemental APG message signal', 'label_ar': 'مؤشر إضافي من APG للرسالة',
                    'explanation': {
                        'en': 'The local APG model found language patterns associated with phishing in its synthetic training data. The displayed verdict comes from the scan checks.',
                        'ar': 'رصد نموذج APG المحلي أنماطًا لغوية مرتبطة بالتصيّد في بيانات تدريبه الاصطناعية. تستند النتيجة المعروضة إلى فحوص الأداة.'}}
        result.setdefault('evidence', []).append(evidence)
    return result
