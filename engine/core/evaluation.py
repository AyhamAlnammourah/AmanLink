"""Offline, label-based evaluation of fixed rules. No external APIs or training."""
from collections import Counter
from hashlib import sha256
import json
import re
from statistics import median
from time import perf_counter

from core.message_analyzer import analyze_message, URLS
from core.link_scanner import scan_link
from core.models import Indicator, aggregate_threat
from core.provenance import analysis_provenance
from pathlib import Path


def evaluate_bundled_messages():
    path = Path(__file__).resolve().parent.parent / 'tests' / 'data' / 'messages_synthetic.json'
    samples = json.loads(path.read_text(encoding='utf-8'))
    return evaluate_dataset(samples, 'Arabic/Jordanian and English synthetic development benchmark',
        '120 authored synthetic cases, balanced by language and label; co-authored with rules, not independent validation.')


def binary_metrics(expected: list[bool], predicted: list[bool]) -> dict:
    tp = sum(a and b for a, b in zip(expected, predicted))
    fp = sum(not a and b for a, b in zip(expected, predicted))
    fn = sum(a and not b for a, b in zip(expected, predicted))
    tn = sum(not a and not b for a, b in zip(expected, predicted))
    ratio = lambda a, b: a / b if b else None
    return {'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn,
            'precision': ratio(tp, tp + fp), 'recall': ratio(tp, tp + fn),
            'f1': ratio(2 * tp, 2 * tp + fp + fn), 'false_positive_rate': ratio(fp, fp + tn)}


def url_only(text: str) -> str:
    urls = list(dict.fromkeys(match.group().rstrip('.,،؛;!?؟)]}') for match in URLS.finditer(text)))[:5]
    indicators = []
    for url in urls:
        result = scan_link(url)
        indicators.extend(Indicator.model_validate(item) for item in result['indicators'])
    return aggregate_threat(indicators).value


def evaluate_dataset(samples: list[dict], name: str, source: str) -> dict:
    if not 2 <= len(samples) <= 500:
        raise ValueError('Provide 2 to 500 labeled samples.')
    if any(not item['text'].strip() for item in samples):
        raise ValueError('Message texts cannot be blank.')
    if len({item['id'] for item in samples}) != len(samples):
        raise ValueError('Sample IDs must be unique.')
    normalized = [re.sub(r'\s+', ' ', item['text'].strip()).casefold() for item in samples]
    if len(set(normalized)) != len(normalized):
        raise ValueError('Duplicate message texts must be removed before evaluation.')
    if sum(len(item['text'].encode('utf-8')) for item in samples) > 1000000:
        raise ValueError('Dataset text exceeds the one-megabyte limit.')
    variants = {'text_only': lambda text: analyze_message(URLS.sub(' ', text))['threat_level'],
                'url_only': url_only, 'combined': lambda text: analyze_message(text)['threat_level']}
    output = {}
    for key, analyze in variants.items():
        rows, elapsed = [], []
        for sample in samples:
            started = perf_counter()
            prediction = analyze(sample['text'])
            elapsed.append((perf_counter() - started) * 1000)
            rows.append({'id': sample['id'], 'label': sample['label'], 'origin': sample['origin'], 'predicted': prediction,
                         'language_group': 'arabic' if re.search(r'[\u0621-\u064a]', sample['text']) else 'english'})
        groups = {'all': rows, 'synthetic': [row for row in rows if row['origin'] == 'synthetic'],
                  'real': [row for row in rows if row['origin'] == 'real'],
                  'arabic': [row for row in rows if row['language_group'] == 'arabic'],
                  'english': [row for row in rows if row['language_group'] == 'english']}
        metrics = {}
        for group, members in groups.items():
            truth = [row['label'] == 'phishing' for row in members]
            metrics[group] = {'count': len(members), 'red_only': binary_metrics(truth, [row['predicted'] == 'potential_threat' for row in members]),
                              'red_or_yellow': binary_metrics(truth, [row['predicted'] != 'no_warning' for row in members])}
        output[key] = {'metrics': metrics, 'predictions': rows,
                       'median_ms': round(median(elapsed), 3), 'total_ms': round(sum(elapsed), 3),
                       'manual_review_count': sum(row['predicted'] == 'use_caution' for row in rows)}
    fingerprint = sha256(json.dumps(sorted(samples, key=lambda row: row['id']), sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
    return {'format': 'amanlink-evaluation-v1', 'name': name, 'source': source, 'dataset_sha256': fingerprint,
            'analysis': analysis_provenance(), 'sample_count': len(samples), 'origins': dict(Counter(row['origin'] for row in samples)),
            'labels': dict(Counter(row['label'] for row in samples)), 'samples_without_urls': sum(not URLS.search(row['text']) for row in samples),
            'language_group_basis': 'Arabic-letter presence vs other text; not full language identification.',
            'variants': output, 'external_apis_used': [],
            'limitations': ['Labels and real/synthetic origins are supplied by the uploader, not independently verified.',
                           'This evaluates fixed local rules, not a trained or accuracy-calibrated AI model.',
                           'Synthetic and real results are separated. Synthetic results do not establish real-world performance.',
                           'Only five unique visible links per message are analyzed. QR, images, hidden destinations, and OCR are outside this text benchmark.',
                           'No model is trained here. A fresh independent test set is needed after tuning rules against this dataset.',
                           'Undefined metrics are null, not zero. Timings vary by machine and are not reproducible metrics.',
                           'Exported results contain IDs and predictions, not original message text. Keep the original labeled file separately to rerun.']}
