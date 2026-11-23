"""CPU-only training with immutable group holdouts and passive artifact export."""
import hashlib
import json
from collections import Counter
from core.local_model import (FEATURE_NAMES, FEATURE_VERSION, SCHEMA, artifact_digest,
                              decision_value, features, validate_artifact)

BENIGN_REGRESSIONS = ('http://documentation.example.test/guide', 'https://accounts.example.test/login',
                      'https://library.example.test/دليل', 'https://service.example.test/otp-help',
                      'https://portal.example.test/account')


def grouped_rows(rows):
    from tldextract import TLDExtract
    from urllib.parse import urlsplit
    import re
    extract = TLDExtract(suffix_list_urls=(), cache_dir=None)
    if not isinstance(rows, list) or not 20 <= len(rows) <= 10000:
        raise ValueError('Use 20 to 10000 labeled URLs')
    normalized = set()
    prepared = []
    groups = {}
    # Connected components keep any shared domain or normalized template together.
    parent = list(range(len(rows)))

    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    for index, row in enumerate(rows):
        if set(row) != {'url', 'label'} or type(row['label']) is not int or row['label'] not in (0, 1):
            raise ValueError('Invalid training row')
        url = row['url']
        if not isinstance(url, str) or not 1 <= len(url) <= 2000:
            raise ValueError('Invalid URL')
        normalized_url = url.strip().casefold()
        if normalized_url in normalized:
            raise ValueError('Duplicate training URL')
        normalized.add(normalized_url)
        parsed = urlsplit(url if '://' in url else 'https://' + url)
        host = parsed.hostname or ''
        suffix = extract(host)
        domain = suffix.top_domain_under_public_suffix or host
        if not domain:
            raise ValueError('Missing group domain')
        # Keep related path/query variants together even across different domains.
        template = re.sub(r'\d+', '#', parsed.path.casefold()) + '?' + '&'.join(sorted(
            key.partition('=')[0].casefold() for key in parsed.query.split('&') if key))
        keys = ['domain:' + domain]
        if len(parsed.path) > 8 and parsed.path not in ('/index.html', '/index.php'):
            keys.append('template:' + template)
        for key in keys:
            if key in groups:
                parent[find(index)] = find(groups[key])
            groups[key] = index
        prepared.append((url, row['label'], features(url)))
    output = []
    for index, row in enumerate(prepared):
        group = hashlib.sha256(str(find(index)).encode()).hexdigest()
        output.append((*row, group))
    return output


def train(payload):
    import platform
    import sklearn
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedGroupKFold
    from sklearn.preprocessing import StandardScaler
    from threadpoolctl import threadpool_limits
    original_rows = payload['rows']
    if not isinstance(original_rows, list) or any(not isinstance(row, dict) or not isinstance(row.get('url'), str) for row in original_rows):
        raise ValueError('Invalid training rows')
    rows = sorted(original_rows, key=lambda row: row['url'])
    original_indices = {row['url']: index for index, row in enumerate(original_rows)}
    provenance = payload['provenance']
    if set(provenance) != {'kind', 'source', 'license'}:
        raise ValueError('Provenance required')
    prepared = grouped_rows(rows)
    vectors = np.asarray([row[2] for row in prepared], dtype=np.float64)
    labels = np.asarray([row[1] for row in prepared])
    groups = np.asarray([row[3] for row in prepared])
    seed = 20261117
    splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
    train_index, test_index = next(splitter.split(vectors, labels, groups))
    inner = StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=seed)
    train_local, validation_local = next(inner.split(vectors[train_index], labels[train_index], groups[train_index]))
    validation_index = train_index[validation_local]
    train_index = train_index[train_local]
    supports = {name: Counter(int(labels[index]) for index in indices)
                for name, indices in [('train', train_index), ('validation', validation_index), ('test', test_index)]}
    if any(min(counts.get(0, 0), counts.get(1, 0)) < 2 for counts in supports.values()):
        raise ValueError('Insufficient independent class/group support')
    with threadpool_limits(limits=1):
        scaler = StandardScaler().fit(vectors[train_index])
        estimator = LogisticRegression(solver='liblinear', max_iter=300, random_state=seed)
        estimator.fit(scaler.transform(vectors[train_index]), labels[train_index])
    dataset_digest = hashlib.sha256(json.dumps(sorted(rows, key=lambda row: row['url']), sort_keys=True,
                                               separators=(',', ':')).encode()).hexdigest()
    artifact = {'schema': SCHEMA, 'feature_version': FEATURE_VERSION, 'feature_names': list(FEATURE_NAMES),
                'scope': 'url', 'means': scaler.mean_.tolist(), 'scales': scaler.scale_.tolist(),
                'coefficients': estimator.coef_[0].tolist(), 'intercept': float(estimator.intercept_[0]),
                'threshold': .5, 'calibrated': False,
                'provenance': {**provenance, 'dataset_sha256': dataset_digest, 'seed': seed,
                               'training_count': len(train_index)}}
    validate_artifact(artifact)
    # Choose a threshold using validation only, with a conservative fixed FPR budget.
    choices = []
    for threshold in (.5, .6, .7, .8, .9, .95, .99):
        artifact['threshold'] = threshold
        metrics = score_rows(artifact, [rows[int(index)] for index in validation_index])
        if metrics['false_positive_rate'] <= .05:
            choices.append((metrics['recall'], threshold))
    if not choices:
        raise ValueError('No threshold meets validation quality budget')
    artifact['threshold'] = max(choices)[1]
    partitions = {'train': train_index, 'validation': validation_index, 'test': test_index}
    split_report = {name: {'count': len(indices), 'groups': sorted(set(str(groups[index]) for index in indices)),
                          'class_counts': {str(key): value for key, value in supports[name].items()},
                          'indices': [original_indices[rows[int(index)]['url']] for index in indices]}
                    for name, indices in partitions.items()}
    return {'artifact': artifact, 'artifact_sha256': artifact_digest(artifact),
            'report': {'schema': 'amanlink-model-training-v1', 'dataset_kind': provenance['kind'],
                       'dataset_sha256': dataset_digest, 'sample_count': len(rows), 'splits': split_report,
                       'runtime': {'python': platform.python_version(), 'scikit_learn': sklearn.__version__,
                                   'algorithm': 'LogisticRegression-liblinear'},
                       'validation': score_rows(artifact, [rows[int(index)] for index in validation_index]),
                       'test': score_rows(artifact, [rows[int(index)] for index in test_index]),
                       'probabilities_displayed': False}}


def score_rows(artifact, rows):
    validate_artifact(artifact)
    if not isinstance(rows, list) or not 2 <= len(rows) <= 10000:
        raise ValueError('Evaluation sample count')
    tp = fp = fn = tn = 0
    for row in rows:
        if set(row) != {'url', 'label'} or type(row['label']) is not int or row['label'] not in (0, 1):
            raise ValueError('Invalid evaluation row')
        predicted = decision_value(artifact, row['url']) >= artifact['threshold']
        positive = row['label'] == 1
        tp += positive and predicted
        fp += not positive and predicted
        fn += positive and not predicted
        tn += not positive and not predicted
    ratio = lambda a, b: a / b if b else None
    return {'count': len(rows), 'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn,
            'precision': ratio(tp, tp + fp), 'recall': ratio(tp, tp + fn),
            'f1': ratio(2 * tp, 2 * tp + fp + fn), 'false_positive_rate': ratio(fp, fp + tn),
            'false_negative_rate': ratio(fn, tp + fn)}


def compare_candidate(payload):
    candidate = payload['candidate']
    previous = payload.get('previous')
    rows = payload['rows']
    new = evaluate_experiment({'artifact': candidate, 'rows': rows})['B_rules_and_model']
    old = evaluate_experiment({'artifact': previous, 'rows': rows})['B_rules_and_model'] if previous else score_rules(rows)
    minimum = payload.get('minimum_class_count', 2)
    max_fpr = payload.get('max_false_positive_rate', .05)
    min_recall = payload.get('min_recall', .8)
    maximum_regressions = payload.get('max_benign_regression_warnings', 0)
    if type(minimum) is not int or not 2 <= minimum <= 5000 or any(type(v) not in (float, int) or not 0 <= v <= 1 for v in (max_fpr, min_recall)):
        raise ValueError('Invalid quality gates')
    if type(maximum_regressions) is not int or not 0 <= maximum_regressions <= len(BENIGN_REGRESSIONS):
        raise ValueError('Invalid benign regression gate')
    benign_warnings = sum(decision_value(candidate, url) >= candidate['threshold'] for url in BENIGN_REGRESSIONS)
    supported = min(new['tp'] + new['fn'], new['fp'] + new['tn']) >= minimum
    passed = supported and benign_warnings <= maximum_regressions and new['recall'] is not None and new['false_positive_rate'] is not None \
        and new['recall'] >= min_recall and new['false_positive_rate'] <= max_fpr
    if old:
        passed = passed and old['count'] == new['count'] and old['recall'] is not None \
            and old['false_positive_rate'] is not None and new['recall'] >= old['recall'] \
            and new['false_positive_rate'] <= old['false_positive_rate']
    errors = []
    from core.link_scanner import scan_link
    for number, row in enumerate(rows, 1):
        baseline = scan_link(row['url'])
        if baseline['details'].get('analysis_status') != 'ok':
            continue
        predicted = baseline['threat_level'] == 'potential_threat' or decision_value(candidate, row['url']) >= candidate['threshold']
        if predicted != (row['label'] == 1) and len(errors) < 200:
            errors.append({'row': number, 'type': 'false_positive' if predicted else 'false_negative'})
    cohort_digest = hashlib.sha256(json.dumps(sorted(rows, key=lambda row: row['url']), sort_keys=True,
                                              separators=(',', ':')).encode()).hexdigest()
    return {'candidate_sha256': artifact_digest(candidate), 'cohort_sha256': cohort_digest, 'errors': errors,
            'benign_regressions': {'count': len(BENIGN_REGRESSIONS), 'warning_count': benign_warnings},
            'previous_sha256': artifact_digest(previous) if previous else None,
            'passed': bool(passed), 'supported': supported, 'candidate': new, 'previous': old,
            'gates': {'minimum_class_count': minimum, 'max_false_positive_rate': max_fpr, 'min_recall': min_recall,
                      'max_benign_regression_warnings': maximum_regressions}}


def score_rules(rows):
    from core.link_scanner import scan_link
    from core.evaluation import binary_metrics
    expected, predictions = [], []
    unavailable = 0
    for row in rows:
        result = scan_link(row['url'])
        if result['details'].get('analysis_status') != 'ok':
            unavailable += 1
            continue
        expected.append(row['label'] == 1)
        predictions.append(result['threat_level'] == 'potential_threat')
    report = binary_metrics(expected, predictions)
    report.update(count=len(expected), unavailable=unavailable,
                  false_negative_rate=report['fn'] / (report['tp'] + report['fn']) if report['tp'] + report['fn'] else None)
    return report


def evaluate_experiment(payload):
    import math
    import statistics
    import time
    from core.evaluation import binary_metrics
    from core.link_scanner import scan_link
    artifact = validate_artifact(payload['artifact'])
    rows = payload['rows']
    if not isinstance(rows, list) or not 2 <= len(rows) <= 10000:
        raise ValueError('Experiment size limit')
    expected, base, combined = [], [], []
    baseline_times, hybrid_times = [], []
    unavailable = 0
    for row in rows:
        start = time.perf_counter()
        result = scan_link(row['url'])
        baseline_times.append((time.perf_counter() - start) * 1000)
        if result['details'].get('analysis_status') != 'ok':
            unavailable += 1
            continue
        baseline = result['threat_level'] == 'potential_threat'
        start = time.perf_counter()
        model = decision_value(artifact, row['url']) >= artifact['threshold']
        hybrid_times.append(baseline_times[-1] + (time.perf_counter() - start) * 1000)
        expected.append(row['label'] == 1)
        base.append(baseline)
        combined.append(baseline or model)

    def interval(successes, count):
        if not count:
            return None
        z = 1.959963984540054
        p = successes / count
        denominator = 1 + z * z / count
        midpoint = (p + z * z / (2 * count)) / denominator
        half = z * math.sqrt(p * (1 - p) / count + z * z / (4 * count * count)) / denominator
        return [max(0, midpoint - half), min(1, midpoint + half)]

    def report(predictions, times):
        metrics = binary_metrics(expected, predictions)
        metrics.update(count=len(expected), unavailable=unavailable,
                       false_negative_rate=metrics['fn'] / (metrics['tp'] + metrics['fn']) if metrics['tp'] + metrics['fn'] else None)
        metrics['recall_interval_95'] = interval(metrics['tp'], metrics['tp'] + metrics['fn'])
        metrics['false_positive_interval_95'] = interval(metrics['fp'], metrics['fp'] + metrics['tn'])
        times = sorted(times)
        metrics['median_ms'] = statistics.median(times) if times else None
        metrics['p95_ms'] = times[min(len(times) - 1, math.ceil(.95 * len(times)) - 1)] if times else None
        return metrics

    return {'schema': 'amanlink-ablation-v1', 'dataset_kind': artifact['provenance']['kind'],
            'positive_threshold': 'potential_threat',
            'artifact_sha256': artifact_digest(artifact), 'A_rules': report(base, baseline_times),
            'B_rules_and_model': report(combined, hybrid_times),
            'C_behavior': {'status': 'unavailable', 'reason': 'url_only_cohort',
                           'explanation': {'en': 'This URL-only cohort has no behavioral ground truth.',
                                           'ar': 'لا تتضمن مجموعة الروابط هذه وسومًا مرجعية للسلوك.'}},
            'confidence_method': 'Wilson binomial intervals; clustered dependence is a limitation',
            'probabilities_displayed': False}


def evaluate_controlled(payload):
    from core.controlled_lab import analyze_fixture, FIXTURE_IDS
    from core.link_scanner import scan_link
    from core.evaluation import binary_metrics
    artifact = validate_artifact(payload['artifact'])
    truth, a, b, c = [], [], [], []
    rows = []
    for fixture_id in FIXTURE_IDS:
        behavior = analyze_fixture(fixture_id, True, True)
        # The same controlled base address is known from the reviewed fixture.
        from pathlib import Path
        fixture = json.loads((Path(__file__).resolve().parents[1] / 'lab_fixtures' / (fixture_id + '.json')).read_text())
        baseline = scan_link(fixture['base'])['threat_level'] == 'potential_threat'
        hybrid = baseline or decision_value(artifact, fixture['base']) >= artifact['threshold']
        with_behavior = hybrid or behavior['threat_level'] == 'potential_threat'
        expected = fixture_id != 'legitimate'
        truth.append(expected)
        a.append(baseline)
        b.append(hybrid)
        c.append(with_behavior)
        rows.append({'fixture_id': fixture_id, 'label': int(expected), 'A': baseline, 'B': hybrid,
                     'C': with_behavior, 'C_unavailable_fallback': hybrid,
                     'origin': 'controlled_simulation', 'blocked_count': behavior['details']['protection']['blocked_count']})
    return {'schema': 'amanlink-controlled-ablation-v1', 'dataset_kind': 'synthetic', 'sample_count': len(rows),
            'model_training_kind': artifact['provenance']['kind'], 'artifact_sha256': artifact_digest(artifact),
            'A_rules': binary_metrics(truth, a), 'B_rules_and_model': binary_metrics(truth, b),
            'C_with_controlled_behavior': binary_metrics(truth, c), 'C_unavailable_fallback': binary_metrics(truth, b),
            'rows': rows, 'origin': 'controlled_simulation', 'probabilities_displayed': False,
            'limitations': {'en': 'Three authored cases demonstrate the policy workflow. They do not measure field accuracy.',
                            'ar': 'توضح ثلاث حالات مؤلفة مسار سياسة الحماية. لا تقيس الدقة في الاستخدام الواقعي.'}}
