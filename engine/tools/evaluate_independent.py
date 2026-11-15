"""Offline, metadata-only evaluation of labeled scanner examples.

Input samples are read only for the current run. The JSON output contains
aggregate metrics, fingerprints, and generated row numbers, never sample text,
URLs, source paths, or file contents.
"""
import argparse
import csv
import hashlib
import json
import math
import re
import statistics
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ENGINE_ROOT = Path(__file__).resolve().parents[1]
if str(ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(ENGINE_ROOT))

from core.evaluation_v2 import VERDICTS
from core.provenance import analysis_provenance

MANIFEST_FIELDS = ['id', 'scanner', 'expected', 'kind', 'source', 'text', 'url', 'path']
SCANNERS = ('link', 'sms', 'message', 'file', 'qr', 'email', 'domain', 'breach')
KINDS = ('real', 'synthetic')
EXTERNAL_ONLY = {'domain', 'breach'}
MAX_ROWS = 10000
MAX_MANIFEST_BYTES = 20 * 1024 * 1024
MAX_SAMPLE_BYTES = 16 * 1024 * 1024


class DatasetError(ValueError):
    """Safe dataset error; deliberately does not include raw field values."""


def _source_slug(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_.:-]{1,80}', value) is not None


def _read_manifest(path):
    path = Path(path)
    if not path.is_file() or path.stat().st_size > MAX_MANIFEST_BYTES:
        raise DatasetError('manifest_unavailable_or_too_large')
    try:
        with path.open('r', encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != MANIFEST_FIELDS:
                raise DatasetError('invalid_manifest_columns')
            rows = []
            ids = set()
            for row in reader:
                if None in row or any(not isinstance(row.get(key), str) for key in MANIFEST_FIELDS):
                    raise DatasetError('invalid_manifest_row')
                if len(rows) >= MAX_ROWS:
                    raise DatasetError('too_many_samples')
                if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', row['id']) or row['id'] in ids:
                    raise DatasetError('invalid_or_duplicate_sample_id')
                ids.add(row['id'])
                if row['scanner'] not in SCANNERS or row['expected'] not in VERDICTS or row['kind'] not in KINDS:
                    raise DatasetError('invalid_scanner_label_or_kind')
                if not _source_slug(row['source']):
                    raise DatasetError('invalid_source_identifier')
                if any('\x00' in row[key] for key in ('text', 'url', 'path')):
                    raise DatasetError('invalid_sample_field')
                if len(row['text']) > 10000 or len(row['url']) > 2000 or len(row['path']) > 512:
                    raise DatasetError('sample_field_too_large')
                rows.append(row)
            if len(rows) < 2:
                raise DatasetError('dataset_requires_two_samples')
            return rows
    except UnicodeError:
        raise DatasetError('manifest_encoding_invalid') from None


def _load_sample_file(path_text, root):
    if not path_text:
        raise DatasetError('sample_file_required')
    root = Path(root).resolve(strict=True)
    path = (root / path_text).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file():
        raise DatasetError('sample_file_outside_data_root')
    size = path.stat().st_size
    if size <= 0 or size > MAX_SAMPLE_BYTES:
        raise DatasetError('sample_file_size_invalid')
    data = path.read_bytes()
    if len(data) != size:
        raise DatasetError('sample_file_read_incomplete')
    return path.name, data


def _scan(scanner, row, data_root, preloaded_file=None):
    if scanner in EXTERNAL_ONLY:
        return None, 'not_evaluated_external', None
    if scanner == 'link':
        if not row['url'].strip():
            return None, 'not_applicable', None
        from core.link_scanner import scan_link
        result = scan_link(row['url'].strip())
    elif scanner == 'sms':
        if not row['text'].strip():
            return None, 'not_applicable', None
        from core.sms_scanner import scan_sms
        result = scan_sms(row['text'].strip())
    elif scanner == 'message':
        if not row['text'].strip() and not row['url'].strip():
            return None, 'not_applicable', None
        from core.message_analyzer import analyze_message
        combined = row['text'].strip() + ('\n' + row['url'].strip() if row['url'].strip() else '')
        result = analyze_message(combined, source='other')
    elif scanner in ('file', 'qr', 'email'):
        filename, raw = preloaded_file or _load_sample_file(row['path'], data_root)
        if scanner == 'file':
            from core.file_scanner import scan_file
            result = scan_file(raw, filename)
        elif scanner == 'qr':
            from core.qr_scanner import scan_qr
            result = scan_qr(raw)
        else:
            from core.email_scanner import scan_email
            result = scan_email(raw, dns_consent=False)
    else:
        return None, 'not_evaluated_unsupported', None

    details = result.get('details', {})
    states = [details.get(key) for key in ('analysis_status', 'lookup_status', 'inspection_status', 'decoder_status')]
    if (any(value in ('inconclusive', 'unavailable', 'partial', 'consent_required') for value in states)
            or details.get('input_valid') is False or details.get('verdict_available') is False):
        return result.get('threat_level'), 'unavailable', result
    verdict = result.get('threat_level')
    if verdict not in VERDICTS:
        return None, 'unavailable', result
    return verdict, 'ok', result


def _metrics(rows):
    matrix = {truth: {predicted: 0 for predicted in VERDICTS} for truth in VERDICTS}
    for row in rows:
        matrix[row['expected']][row['predicted']] += 1
    per_class = {}
    defined_f1 = []
    defined_precision = []
    defined_recall = []
    for label in VERDICTS:
        tp = matrix[label][label]
        fp = sum(matrix[actual][label] for actual in VERDICTS if actual != label)
        fn = sum(matrix[label][predicted] for predicted in VERDICTS if predicted != label)
        tn = len(rows) - tp - fp - fn
        precision = tp / (tp + fp) if tp + fp else None
        recall = tp / (tp + fn) if tp + fn else None
        f1 = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None
        if f1 is not None:
            defined_f1.append(f1)
        if precision is not None:
            defined_precision.append(precision)
        if recall is not None:
            defined_recall.append(recall)
        per_class[label] = {'support': tp + fn, 'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn,
                            'precision': precision, 'recall': recall, 'f1': f1}
    accuracy = sum(matrix[label][label] for label in VERDICTS) / len(rows) if rows else None
    return {'confusion_matrix': matrix, 'per_class': per_class,
            'accuracy': accuracy,
            'macro_precision': statistics.mean(defined_precision) if defined_precision else None,
            'macro_recall': statistics.mean(defined_recall) if defined_recall else None,
            'macro_f1': statistics.mean(defined_f1) if defined_f1 else None}


def _percentile(values, fraction):
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, math.ceil(fraction * len(ordered)) - 1)
    return round(ordered[index], 3)


def _group_report(rows):
    scored = [row for row in rows if row['status'] == 'ok']
    durations = [row['latency_ms'] for row in rows if row['latency_ms'] is not None]
    result = {'samples': len(rows), 'scored': len(scored),
              'unavailable': sum(row['status'] == 'unavailable' for row in rows),
              'not_applicable': sum(row['status'] == 'not_applicable' for row in rows),
              'not_evaluated_external': sum(row['status'] == 'not_evaluated_external' for row in rows),
              'not_evaluated_unsupported': sum(row['status'] == 'not_evaluated_unsupported' for row in rows),
              'metrics': _metrics(scored) if scored else None,
              'latency_ms': {'n': len(durations),
                             'median': round(statistics.median(durations), 3) if durations else None,
                             'p95': _percentile(durations, .95),
                             'min': round(min(durations), 3) if durations else None,
                             'max': round(max(durations), 3) if durations else None}}
    return result


def evaluate_rows(rows, data_root, dataset_name):
    if not _source_slug(dataset_name):
        raise DatasetError('invalid_dataset_name')
    evaluated = []
    digest = hashlib.sha256()
    for index, row in enumerate(rows, 1):
        content_hash = None
        started = time.perf_counter_ns()
        preloaded_file = _load_sample_file(row['path'], data_root) if row['scanner'] in ('file', 'qr', 'email') else None
        if preloaded_file is not None:
            content_hash = hashlib.sha256(preloaded_file[1]).hexdigest()
        canonical = {key: row[key] for key in MANIFEST_FIELDS if key != 'path'}
        canonical['file_sha256'] = content_hash
        digest.update(json.dumps(canonical, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
        digest.update(b'\n')
        try:
            predicted, status, _ = _scan(row['scanner'], row, data_root, preloaded_file)
        except OSError:
            predicted, status = None, 'unavailable'
        except Exception:
            # Never log exception text; it can include submitted input values.
            predicted, status = None, 'unavailable'
        latency = round((time.perf_counter_ns() - started) / 1_000_000, 3)
        evaluated.append({'row': index, 'scanner': row['scanner'], 'kind': row['kind'],
                          'expected': row['expected'],
                          'predicted': predicted if status == 'ok' else None,
                          'status': status,
                          'latency_ms': latency if status not in ('not_evaluated_external', 'not_evaluated_unsupported') else None})

    groups = {scanner: {} for scanner in SCANNERS}
    for scanner in SCANNERS:
        for kind in KINDS:
            member_rows = [row for row in evaluated if row['scanner'] == scanner and row['kind'] == kind]
            if member_rows:
                groups[scanner][kind] = _group_report(member_rows)
    present = {row['scanner'] for row in evaluated}
    kinds = {row['kind'] for row in rows}
    provenance_status = 'authored_synthetic_regression_only' if kinds == {'synthetic'} else 'user_declared_provenance_not_independently_verified'
    return {'format': 'amanlink-independent-evaluation-v1', 'dataset_name': dataset_name,
            'dataset_provenance_status': provenance_status,
            'accuracy_claim_warning': 'These metrics describe only the labeled dataset and rule version; user-provided provenance is not verified by the evaluator.',
            'dataset_kind_counts': dict(Counter(row['kind'] for row in rows)),
            'sample_count': len(rows), 'dataset_sha256': digest.hexdigest(),
            'rules_sha256': analysis_provenance()['rules_sha256'],
            'evaluated_at': datetime.now(ZoneInfo('Asia/Amman')).isoformat(),
            'external_apis_used': [], 'raw_samples_included': False,
            'not_evaluated_scanners': {scanner: ('external lookup disabled' if scanner in EXTERNAL_ONLY else 'no labeled samples supplied')
                                       for scanner in SCANNERS if scanner not in present},
            'groups': groups,
            'rows': evaluated}


def evaluate_manifest(manifest, data_root, dataset_name):
    return evaluate_rows(_read_manifest(manifest), data_root, dataset_name)


def evaluate_bundled_synthetic():
    path = ENGINE_ROOT / 'tests' / 'data' / 'evaluation_v2_synthetic.csv'
    rows = []
    try:
        with path.open('r', encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != ['text', 'url', 'label', 'source', 'kind']:
                raise DatasetError('bundled_dataset_schema_invalid')
            for index, sample in enumerate(reader, 1):
                for scanner in ('sms', 'link', 'message'):
                    rows.append({'id': f'{index}_{scanner}', 'scanner': scanner,
                                 'expected': sample['label'], 'kind': sample['kind'],
                                 'source': sample['source'], 'text': sample['text'],
                                 'url': sample['url'], 'path': ''})
    except (OSError, UnicodeError):
        raise DatasetError('bundled_dataset_unavailable') from None
    return evaluate_rows(rows, ENGINE_ROOT, 'bundled_synthetic_development')


def main(argv=None):
    parser = argparse.ArgumentParser(description='Generate an offline, metadata-only scanner evaluation report.')
    parser.add_argument('--manifest', help='UTF-8 CSV manifest with the documented exact header.')
    parser.add_argument('--data-root', help='Root directory containing referenced email/file/QR samples.')
    parser.add_argument('--dataset-name', help='Short source identifier; no spaces or paths.')
    parser.add_argument('--output', required=True, help='Destination for aggregate JSON only.')
    parser.add_argument('--bundled-synthetic', action='store_true', help='Measure only the authored SMS/link/message regression corpus.')
    args = parser.parse_args(argv)
    try:
        if args.bundled_synthetic:
            if args.manifest or args.data_root or args.dataset_name:
                raise DatasetError('choose_one_dataset_mode')
            report = evaluate_bundled_synthetic()
        else:
            if not (args.manifest and args.data_root and args.dataset_name):
                raise DatasetError('manifest_data_root_and_dataset_name_required')
            report = evaluate_manifest(args.manifest, args.data_root, args.dataset_name)
        destination = Path(args.output)
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_suffix(destination.suffix + '.tmp')
        temporary.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        temporary.replace(destination)
        print(json.dumps({'status': 'ok', 'report': str(destination), 'sample_count': report['sample_count'],
                          'dataset_sha256': report['dataset_sha256'], 'raw_samples_included': False}, ensure_ascii=False))
        return 0
    except DatasetError as error:
        print(json.dumps({'status': 'invalid_dataset', 'reason': str(error)}), file=sys.stderr)
        return 2
    except OSError:
        print(json.dumps({'status': 'report_write_failed'}), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
