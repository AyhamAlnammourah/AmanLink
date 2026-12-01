"""Verify and evaluate every CSV in the pinned public APG augmentation corpus."""
from collections import Counter, defaultdict
from array import array
import csv
import hashlib
import io
import platform

from core.apg_message_model import (APG_REVISION, ARABIC, FEATURE_COUNT, MAX_TEXT, VERSION,
                                    decision_value, feature_vector, message_tokens, validate_artifact)
from core.local_model import artifact_digest
from core.quality_metrics import binary_metrics

SOURCE = 'https://github.com/hashme-husban/APG-Arabic-Phishing-Guard'
FILES = {
    'arabic_dataset_core_sms_email_balanced.csv': (608, 'f0a97dc8f5ff7193d3cfee96981b9a95e3d53b16d996fa00453df09bbad72367'),
    'arabic_phishing_dataset_batch1.csv': (1000, '3e56a5b37c3a605d6852c0ba4198cb76c31c7aef5b391d055de53008cacec04a'),
    'arabic_phishing_dataset_batch2.csv': (1000, '935666057f2a11e226be508298bdb5d4f7aa7d8d017cf2bcda771b4368553350'),
    'arabic_phishing_dataset_batch3.csv': (1000, 'a1fafed5eec059b6892d1d8b1c087cb4cd95f530a8ac95bbf905a7e691562d89'),
    'arabic_phishing_dataset_batch4.csv': (1000, '6c6b144c08cced09053b50973b49a66bbfb4ed24afc542897d03c981ad045b0b'),
    'arabic_phishing_dataset_batch5.csv': (1000, 'fd3916586d9c511499b84c355bcf6b4015778a533ea26a66dd623799e9a98a71'),
    'arabic_phishing_dataset_batch6_5000.csv': (5000, '1011b2705dd7d5af47c3c1935920d3c6b73bcc39c68ef8379841e2a05c488fda'),
    'dataset2.csv': (495, 'c8bb915b1e283afca76382f051a28106ca1659387dc1283d8526fe6196f30a19'),
}
SOURCE_SPLITS = {'arabic_phishing_dataset_batch4.csv': 'test', 'arabic_phishing_dataset_batch5.csv': 'validation'}
PRIORITY = ('train', 'validation', 'test')
LABELS = {'0': False, 'legit': False, '1': True, 'phishing': True}
SEED = 20261201


def prepare_corpus(files):
    if set(files) != set(FILES):
        raise ValueError('All eight APG files are required')
    by_file = {}
    groups = defaultdict(list)
    for name, (expected_rows, digest) in FILES.items():
        source = files[name]
        if hashlib.sha256(source.encode('utf-8')).hexdigest() != digest:
            raise ValueError('APG file digest mismatch')
        stats = dict(rows=0, embedded_header=0, invalid_label=0, invalid_text=0, outside_scope=0, label_conflict=0,
                     train=0, validation=0, test=0, sha256=digest)
        by_file[name] = stats
        # The published files include nonstandard quoting. Pin both bytes and parsed row counts.
        reader = csv.DictReader(io.StringIO(source.removeprefix('\ufeff'), newline=''))
        if not {'text', 'label'} <= set(reader.fieldnames or ()):
            raise ValueError('Invalid APG file columns')
        for row in reader:
            stats['rows'] += 1
            if all(row.get(field) == field for field in reader.fieldnames):
                stats['embedded_header'] += 1
                continue
            label = LABELS.get((row['label'] or '').strip().casefold())
            text = (row['text'] or '').strip()
            if label is None:
                stats['invalid_label'] += 1
            elif not 0 < len(text) <= MAX_TEXT:
                stats['invalid_text'] += 1
            elif not ARABIC.search(text):
                stats['outside_scope'] += 1
            else:
                groups[message_tokens(text)].append((name, text, label))
        if stats['rows'] != expected_rows:
            raise ValueError('APG row count mismatch')
    partitions = {split: [] for split in PRIORITY}
    for tokens, members in groups.items():
        if len({label for _, _, label in members}) > 1:
            for name, _, _ in members:
                by_file[name]['label_conflict'] += 1
            continue
        split = max((SOURCE_SPLITS.get(name, 'train') for name, _, _ in members), key=PRIORITY.index)
        for name, text, label in members:
            by_file[name][split] += 1
            partitions[split].append((text, label, tokens))
    return partitions, by_file


def evaluate(artifact, rows):
    from core.message_analyzer import analyze_message

    labels = [label for _, label, _ in rows]
    model = [decision_value(artifact, feature_vector(tokens)) >= artifact['threshold'] for _, _, tokens in rows]
    rules = []
    for (text, _, _), label in zip(rows, labels):
        result = analyze_message(text)
        if result['details']['analysis_status'] == 'ok':
            rules.append((label, result['threat_level'] != 'no_warning'))
    return {'rows': len(rows), 'normalized_groups': len({tokens for _, _, tokens in rows}),
            'labels': {str(int(label)): count for label, count in Counter(labels).items()},
            'model': binary_metrics(labels, model), 'rules_inconclusive': len(rows) - len(rules),
            'rules_caution_or_higher': binary_metrics([label for label, _ in rules], [warning for _, warning in rules])}


def train_apg(payload):
    from scipy.sparse import csr_matrix
    from sklearn import __version__ as sklearn_version
    from sklearn.linear_model import LogisticRegression
    from threadpoolctl import threadpool_limits

    partitions, audit = prepare_corpus(payload['files'])
    if any(len({label for _, label, _ in rows}) != 2 for rows in partitions.values()):
        raise ValueError('Both labels are required in each APG split')
    data, column, offsets = array('d'), array('i'), array('i', [0])
    for _, _, tokens in partitions['train']:
        for index, value in sorted(feature_vector(tokens).items()):
            column.append(index)
            data.append(value)
        offsets.append(len(data))
    vectors = csr_matrix((data, column, offsets), shape=(len(partitions['train']), FEATURE_COUNT))
    labels = [label for _, label, _ in partitions['train']]
    estimator = LogisticRegression(solver='liblinear', max_iter=300, random_state=SEED)
    with threadpool_limits(limits=1):
        estimator.fit(vectors, labels)
    digest = hashlib.sha256(''.join(digest for _, digest in FILES.values()).encode('ascii')).hexdigest()
    artifact = {'version': VERSION, 'revision': APG_REVISION, 'coefficients': estimator.coef_[0].tolist(),
                'intercept': float(estimator.intercept_[0]), 'threshold': 0., 'dataset_sha256': digest,
                'training_rows': len(labels)}
    negatives = sorted(decision_value(artifact, feature_vector(tokens))
                       for _, label, tokens in partitions['validation'] if not label)
    allowed_false_alarms = len(negatives) // 20
    cutoff = negatives[-allowed_false_alarms - 1]
    artifact['threshold'] = cutoff + max(1., abs(cutoff)) * 1e-12
    validate_artifact(artifact)
    return {'artifact': artifact, 'artifact_sha256': artifact_digest(artifact), 'report': {
        'source': SOURCE, 'revision': APG_REVISION, 'dataset_kind': 'synthetic', 'use': 'local_research_advisory',
        'dataset_sha256': digest, 'rows_audited': sum(item['rows'] for item in audit.values()),
        'files': audit, 'training': {'rows': len(labels), 'normalized_groups': len({tokens for _, _, tokens in partitions['train']})},
        'validation': evaluate(artifact, partitions['validation']), 'test': evaluate(artifact, partitions['test']),
        'runtime': {'python': platform.python_version(), 'scikit_learn': sklearn_version, 'seed': SEED},
        'verdict_changes': False, 'probability_available': False}}
