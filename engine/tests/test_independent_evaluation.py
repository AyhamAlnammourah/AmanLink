"""Privacy, scoring and path-boundary tests for the offline evaluator."""
import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.evaluate_independent import (
    DatasetError, _metrics, evaluate_bundled_synthetic, evaluate_manifest,
)


class IndependentEvaluationTest(unittest.TestCase):
    def test_multiclass_confusion_and_undefined_metrics(self):
        metrics = _metrics([
            {'expected': 'potential_threat', 'predicted': 'potential_threat'},
            {'expected': 'potential_threat', 'predicted': 'no_warning'},
            {'expected': 'use_caution', 'predicted': 'no_warning'},
            {'expected': 'no_warning', 'predicted': 'no_warning'},
        ])
        self.assertEqual(1, metrics['confusion_matrix']['potential_threat']['potential_threat'])
        self.assertEqual(1, metrics['confusion_matrix']['potential_threat']['no_warning'])
        self.assertEqual(0.5, metrics['per_class']['potential_threat']['recall'])
        self.assertEqual(0.5, metrics['per_class']['no_warning']['f1'])
        self.assertIsNone(metrics['per_class']['use_caution']['precision'])
        self.assertEqual(0.5, metrics['accuracy'])
        self.assertAlmostEqual(2 / 3, metrics['macro_precision'])
        self.assertEqual(0.5, metrics['macro_recall'])

    def test_report_contains_metrics_and_never_contains_raw_text_or_file_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / 'manifest.csv'
            marker = 'PRIVATE-RAW-SAMPLE-72c4d1'
            with manifest.open('w', encoding='utf-8', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=['id', 'scanner', 'expected', 'kind', 'source', 'text', 'url', 'path'])
                writer.writeheader()
                writer.writerow({'id': 'one', 'scanner': 'sms', 'expected': 'potential_threat', 'kind': 'real',
                                 'source': 'public_corpus', 'text': marker, 'url': '', 'path': ''})
                writer.writerow({'id': 'two', 'scanner': 'sms', 'expected': 'no_warning', 'kind': 'real',
                                 'source': 'public_corpus', 'text': 'ordinary text', 'url': '', 'path': ''})
            def scan_sms(text):
                return {'threat_level': 'potential_threat' if marker in text else 'no_warning', 'details': {}}
            with patch('core.sms_scanner.scan_sms', side_effect=scan_sms):
                report = evaluate_manifest(manifest, root, 'public_sms_v1')
            encoded = json.dumps(report)
            self.assertNotIn(marker, encoded)
            self.assertNotIn(str(manifest), encoded)
            self.assertFalse(report['raw_samples_included'])
            self.assertEqual(2, report['groups']['sms']['real']['scored'])
            self.assertEqual(1, report['groups']['sms']['real']['metrics']['per_class']['potential_threat']['tp'])
            self.assertEqual(2, report['groups']['sms']['real']['latency_ms']['n'])

    def test_external_scanners_are_reported_unscored_without_network_calls(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / 'manifest.csv'
            with manifest.open('w', encoding='utf-8', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=['id', 'scanner', 'expected', 'kind', 'source', 'text', 'url', 'path'])
                writer.writeheader()
                for index, verdict in enumerate(('potential_threat', 'no_warning'), 1):
                    writer.writerow({'id': str(index), 'scanner': 'domain', 'expected': verdict, 'kind': 'real',
                                     'source': 'public_domain_feed', 'text': f'domain{index}.example', 'url': '', 'path': ''})
            report = evaluate_manifest(manifest, root, 'offline_domain_labels')
            group = report['groups']['domain']['real']
            self.assertEqual(0, group['scored'])
            self.assertEqual(2, group['not_evaluated_external'])
            self.assertIsNone(group['metrics'])
            self.assertEqual([], report['external_apis_used'])

    def test_file_paths_cannot_escape_selected_data_root(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outside = root.parent / (root.name + '-outside.bin')
            outside.write_bytes(b'fixture')
            manifest = root / 'manifest.csv'
            with manifest.open('w', encoding='utf-8', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=['id', 'scanner', 'expected', 'kind', 'source', 'text', 'url', 'path'])
                writer.writeheader()
                for index in (1, 2):
                    writer.writerow({'id': str(index), 'scanner': 'file', 'expected': 'no_warning', 'kind': 'real',
                                     'source': 'public_file_set', 'text': '', 'url': '', 'path': '..\\' + outside.name})
            with self.assertRaises(DatasetError):
                evaluate_manifest(manifest, root, 'file_validation')
            outside.unlink()

    def test_bundled_report_is_explicitly_synthetic_and_has_only_aggregate_rows(self):
        report = evaluate_bundled_synthetic()
        self.assertEqual(378, report['sample_count'])
        self.assertEqual({'synthetic': 378}, report['dataset_kind_counts'])
        self.assertFalse(report['raw_samples_included'])
        self.assertEqual(126, report['groups']['sms']['synthetic']['scored'])
        self.assertEqual(17, report['groups']['link']['synthetic']['scored'])
        self.assertEqual(109, report['groups']['link']['synthetic']['not_applicable'])
        self.assertEqual(126, report['groups']['message']['synthetic']['scored'])
        self.assertEqual([], report['external_apis_used'])


if __name__ == '__main__':
    unittest.main()
