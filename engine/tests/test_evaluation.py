import json
import unittest
from unittest.mock import patch

import httpx
import main
from core.evaluation import binary_metrics, evaluate_dataset
from core.provenance import rules_digest


class EvaluationTest(unittest.TestCase):
    def samples(self):
        return [dict(id='one', text='Send OTP now', label='phishing', origin='synthetic'),
                dict(id='two', text='See you at the library.', label='benign', origin='real'),
                dict(id='three', text='https://google.com@evil-example.xyz', label='phishing', origin='synthetic')]

    def test_known_confusion_matrix_and_undefined_metrics(self):
        metrics = binary_metrics([True, True, False, False], [True, False, True, False])
        self.assertEqual([metrics[key] for key in ('tp', 'fp', 'fn', 'tn')], [1, 1, 1, 1])
        self.assertEqual(metrics['f1'], 0.5)
        self.assertEqual(metrics['false_positive_rate'], 0.5)
        self.assertIsNone(binary_metrics([], [])['f1'])
        self.assertIsNone(binary_metrics([False], [False])['precision'])

    def test_dataset_evaluates_three_variants_without_saving_messages(self):
        report = evaluate_dataset(self.samples(), 'Test', 'Synthetic and manually labeled examples')
        self.assertEqual(set(report['variants']), {'text_only', 'url_only', 'combined'})
        self.assertEqual(report['origins'], {'synthetic': 2, 'real': 1})
        for variant in report['variants'].values():
            self.assertEqual(variant['metrics']['all']['count'], 3)
            self.assertEqual(variant['metrics']['real']['count'], 1)
            self.assertEqual(variant['metrics']['synthetic']['count'], 2)
        self.assertNotIn('Send OTP now', json.dumps(report))
        self.assertNotIn('https://google.com@evil-example.xyz', json.dumps(report))
        self.assertEqual(len(report['dataset_sha256']), 64)
        self.assertEqual(report['analysis']['rules_sha256'], rules_digest())

    def test_metrics_and_fingerprint_are_stable_when_rows_are_reordered(self):
        first = evaluate_dataset(self.samples(), 'Test', 'Manual labels')
        second = evaluate_dataset(list(reversed(self.samples())), 'Test', 'Manual labels')
        self.assertEqual(first['dataset_sha256'], second['dataset_sha256'])
        for key in first['variants']:
            self.assertEqual(first['variants'][key]['metrics'], second['variants'][key]['metrics'])

    def test_duplicate_ids_and_duplicate_normalized_text_are_rejected(self):
        samples = self.samples()
        samples[1]['id'] = samples[0]['id']
        with self.assertRaisesRegex(ValueError, 'IDs'): evaluate_dataset(samples, 'Test', 'Manual labels')
        samples = self.samples()
        samples[1]['text'] = '  SEND   OTP now  '
        with self.assertRaisesRegex(ValueError, 'Duplicate'): evaluate_dataset(samples, 'Test', 'Manual labels')
        samples = self.samples()
        samples[0]['text'] = '  '
        with self.assertRaisesRegex(ValueError, 'blank'): evaluate_dataset(samples, 'Test', 'Manual labels')

    def test_both_thresholds_are_reported_and_empty_group_metrics_are_null(self):
        samples = [dict(id='one', text='Urgent: verify delivery', label='phishing', origin='synthetic'),
                   dict(id='two', text='Team meeting tomorrow', label='benign', origin='synthetic')]
        report = evaluate_dataset(samples, 'Test', 'Manual labels')
        metrics = report['variants']['text_only']['metrics']
        self.assertLess(metrics['all']['red_only']['recall'], metrics['all']['red_or_yellow']['recall'])
        self.assertEqual(metrics['real']['count'], 0)
        self.assertIsNone(metrics['real']['red_only']['recall'])


class EvaluationEndpointTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        import main
        from unittest.mock import patch
        fixture=patch.object(main.settings,'engine_api_secret','synthetic-isolated-engine-fixture')
        fixture.start();self.addCleanup(fixture.stop)
    async def test_private_endpoint_authenticates_and_rejects_bad_labels(self):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url='http://engine.test') as client:
            response = await client.post('/internal/evaluate', json={})
            self.assertEqual(response.status_code, 403)
            payload = {'name': 'Test', 'source': 'Manual labels', 'samples': EvaluationTest().samples()}
            headers = {'X-Engine-Secret': main.settings.engine_api_secret}
            response = await client.post('/internal/evaluate', json=payload, headers=headers)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()['sample_count'], 3)
            payload['samples'][0]['label'] = 'spam'
            response = await client.post('/internal/evaluate', json=payload, headers=headers)
            self.assertEqual(response.status_code, 422)


if __name__ == '__main__': unittest.main()
