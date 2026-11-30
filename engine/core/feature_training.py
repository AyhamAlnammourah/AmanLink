"""CPU URL candidates from numeric metadata. No activation or executable artifacts."""
import hashlib
import json
import math
from core.local_model import FEATURE_NAMES, FEATURE_VERSION, SCHEMA, artifact_digest, validate_artifact


def train_feature_cohort(payload):
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedGroupKFold
    from sklearn.preprocessing import StandardScaler
    from threadpoolctl import threadpool_limits
    from core.quality_metrics import binary_metrics
    from core.local_model import decision_value
    from core.model_training import BENIGN_REGRESSIONS

    cohort = payload['cohort']
    if cohort.get('schema') not in ('amanlink-url-feature-cohort-v1', 'amanlink-url-feature-cohort-v2') or cohort.get('feature_version') != FEATURE_VERSION or cohort.get('feature_names') != list(FEATURE_NAMES):
        raise ValueError('feature_schema')
    rows, provenance = cohort['rows'], cohort['provenance']
    if not isinstance(rows, list) or not 100 <= len(rows) <= 10000 or provenance.get('kind') not in ('real', 'synthetic', 'mixed'):
        raise ValueError('cohort_support')
    for row in rows:
        fields = {'vector', 'label', 'group', 'baseline_verdict'}
        if cohort['schema'].endswith('v2'):
            fields |= {'sample_id', 'group_keys'}
        if set(row) != fields or type(row['label']) is not int or row['label'] not in (0, 1):
            raise ValueError('feature_row')
        if not isinstance(row['group'], str) or len(row['group']) != 64 or any(c not in '0123456789abcdef' for c in row['group']):
            raise ValueError('feature_group')
        if not isinstance(row['vector'], list) or len(row['vector']) != len(FEATURE_NAMES) or any(type(v) not in (float, int) or not math.isfinite(v) or not 0 <= v <= 30 for v in row['vector']):
            raise ValueError('feature_vector')
    if cohort['schema'].endswith('v2'):
        from core.url_review import regroup
        for row in rows:
            hashes = [row['sample_id'], *row['group_keys']] if isinstance(row['group_keys'], list) else []
            if not 2 <= len(hashes) <= 3 or any(not isinstance(v, str) or len(v) != 64 or any(c not in '0123456789abcdef' for c in v) for v in hashes):
                raise ValueError('feature_identity')
        if len({row['sample_id'] for row in rows}) != len(rows):
            raise ValueError('duplicate_samples')
        rows = [dict(row) for row in rows]
        regroup(rows)
    rows = sorted(rows, key=lambda row: json.dumps(row, sort_keys=True))
    vectors, labels, groups = (np.asarray([r[key] for r in rows]) for key in ('vector', 'label', 'group'))
    split = StratifiedGroupKFold(5, shuffle=True, random_state=20261123)
    remaining, test = next(split.split(vectors, labels, groups))
    inner = StratifiedGroupKFold(4, shuffle=True, random_state=20261123)
    a, b = next(inner.split(vectors[remaining], labels[remaining], groups[remaining]))
    train, validation = remaining[a], remaining[b]
    if any(min(sum(labels[ix] == k) for k in (0, 1)) < 5 for ix in (train, validation, test)):
        raise ValueError('independent_class_support')
    with threadpool_limits(limits=1):
        scaler = StandardScaler().fit(vectors[train])
        estimator = LogisticRegression(solver='liblinear', max_iter=300, random_state=20261123)
        estimator.fit(scaler.transform(vectors[train]), labels[train])
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    artifact = {'schema': SCHEMA, 'feature_version': FEATURE_VERSION, 'feature_names': list(FEATURE_NAMES),
        'scope': 'url', 'means': scaler.mean_.tolist(), 'scales': scaler.scale_.tolist(),
        'coefficients': estimator.coef_[0].tolist(), 'intercept': float(estimator.intercept_[0]),
        'threshold': .99, 'calibrated': False, 'provenance': {k: provenance[k] for k in ('kind', 'source', 'license')}}
    artifact['provenance'].update(dataset_sha256=digest, seed=20261123, training_count=len(train))
    if provenance['kind'] == 'mixed':
        artifact['provenance']['kind'] = 'synthetic'
    validate_artifact(artifact)

    def metrics(indices, threshold):
        predictions = estimator.predict_proba(scaler.transform(vectors[indices]))[:, 1] >= threshold
        return binary_metrics([bool(v) for v in labels[indices]], [bool(v) for v in predictions])

    choices = []
    for threshold in (.5, .6, .7, .8, .9, .95, .99):
        measured = metrics(validation, threshold)
        if measured['false_positive_rate'] <= .05:
            choices.append((measured['recall'], threshold))
    if choices:
        artifact['threshold'] = max(choices)[1]
    tested = metrics(test, artifact['threshold'])
    warnings = sum(decision_value(artifact, url) >= artifact['threshold'] for url in BENIGN_REGRESSIONS)
    return {'schema': 'amanlink-feature-training-v1', 'artifact': artifact, 'training_data_kind': provenance['kind'],
        'artifact_sha256': artifact_digest(artifact), 'dataset_sha256': digest,
        'splits': {name: {'count': len(ix), 'groups': sorted(set(groups[ix].tolist()))}
                   for name, ix in (('train', train), ('validation', validation), ('test', test))},
        'validation': metrics(validation, artifact['threshold']), 'test': tested,
        'benign_regression_warnings': warnings,
        'candidate_gate_passed': bool(choices and provenance['kind'] == 'real' and warnings == 0
            and min(sum(labels[test] == k) for k in (0, 1)) >= 20
            and tested['recall'] >= .8 and tested['false_positive_rate'] <= .05),
        'activated': False,
        'limitations': {'en': 'Small URL development cohort. Temporal/external and non-URL tests, fusion evaluation and administrator approval remain required.',
                       'ar': 'مجموعة روابط تطويرية صغيرة. يلزم اختبار زمني وخارجي ولغير الروابط وتقييم الدمج والاعتماد الإداري.'}}
