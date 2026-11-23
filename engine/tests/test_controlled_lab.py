import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from core.attack_reasoning import reason_from_evidence
from core.controlled_lab import (ControlledDispatcher, Form, FormParser, action_decision,
                                 analyze_fixture, make_identity)
from core.resource_limits import Limits, execute


class ControlledLabTest(unittest.TestCase):
    def test_legitimate_form_is_parsed_filled_and_reaches_the_controlled_sink(self):
        with patch('socket.create_connection', side_effect=AssertionError('No networking')):
            result = analyze_fixture('legitimate', True, True)
        self.assertEqual('no_warning', result['threat_level'])
        self.assertEqual(1, result['details']['protection']['dispatch_count'])
        self.assertEqual(2, result['details']['protection']['received_field_count'])
        self.assertEqual(2, result['details']['ghost_identity']['generated_field_count'])
        self.assertEqual('submission_allowed', result['details']['timeline'][-1]['event'])

    def test_cross_origin_and_http_sensitive_submissions_are_actually_blocked(self):
        for fixture in ('cross_origin', 'insecure'):
            result = analyze_fixture(fixture, True, True)
            self.assertEqual('potential_threat', result['threat_level'])
            self.assertEqual(0, result['details']['protection']['dispatch_count'])
            self.assertEqual(1, result['details']['protection']['blocked_count'])
            self.assertEqual('submission_blocked', result['details']['timeline'][-1]['event'])
            self.assertEqual('controlled_simulation', result['details']['origin'])
            self.assertEqual('unavailable', result['details']['isolated_browser']['status'])

    def test_inspection_never_claims_an_identity_attempt_without_its_opt_in(self):
        result = analyze_fixture('cross_origin', True, False)
        self.assertEqual('use_caution', result['threat_level'])
        self.assertEqual(0, result['details']['ghost_identity']['generated_field_count'])
        self.assertEqual(0, result['details']['protection']['blocked_count'])
        self.assertEqual(['form_inspected'], [event['event'] for event in result['details']['timeline']])

    def test_consent_and_fixture_allowlist_precede_any_fixture_read(self):
        for fixture, consent in [('legitimate', False), ('../../.env', True), ('https://anything.test', True)]:
            with patch.object(Path, 'read_bytes') as read, self.assertRaises(ValueError):
                analyze_fixture(fixture, consent)
            read.assert_not_called()

    def test_secrets_are_generated_ephemerally_and_never_exported(self):
        identity = make_identity(['email', 'password'])
        self.assertTrue(identity[0].endswith('@identity.example.test'))
        self.assertNotEqual(identity, make_identity(['email', 'password']))
        with patch('core.controlled_lab.make_identity', return_value=identity.copy()):
            result = analyze_fixture('legitimate', True, True)
        encoded = json.dumps(result)
        for value in identity:
            self.assertNotIn(value, encoded)
        self.assertNotIn('collector.example.test', encoded)
        for item in result['evidence']:
            self.assertTrue(item['source'])
            self.assertTrue(item['explanation']['ar'])
            self.assertTrue(item['explanation']['en'])

    def test_policy_checks_actual_method_and_destination_before_each_dispatch(self):
        sink = ControlledDispatcher()
        for target, method in [('javascript:alert(1)', 'post'), ('https://name:secret@login.example.test/', 'post')]:
            with self.assertRaises(ValueError):
                sink.submit(Form(target, method, ['password']), 'https://login.example.test/', ['synthetic'])
        denied = sink.submit(Form('https://login.example.test/', 'get', ['password']),
                             'https://login.example.test/', ['synthetic'])
        self.assertFalse(denied['allowed'])
        self.assertEqual(0, sink.dispatch_count)

    def test_parser_bounds_and_script_rejection(self):
        for html in ('<script>anything</script>', '<form>' + '<input>' * 257, '<form><form>'):
            with self.assertRaises(ValueError):
                FormParser('https://login.example.test/').feed(html)

    def test_reasoning_references_observed_signals_and_keeps_hypotheses_separate(self):
        result = analyze_fixture('cross_origin', True, True)
        reasoning = result['details']['reasoning']
        signals = {item['signal'] for item in result['evidence']}
        self.assertTrue(reasoning['possible_next_steps'])
        for step in reasoning['possible_next_steps']:
            self.assertEqual('hypothetical', step['status'])
            self.assertTrue(set(step['basis_signals']) <= signals)
            self.assertTrue(step['advice']['ar'])
        self.assertEqual([], reason_from_evidence([])['possible_next_steps'])
        self.assertLessEqual(len(reason_from_evidence(result['evidence'] * 300)['observed']), 200)

    @unittest.skipUnless(os.name == 'nt', 'Actual Windows bounded worker')
    def test_controlled_lab_runs_in_real_bounded_worker(self):
        execution = execute('controlled_lab', {'fixture_id': 'cross_origin', 'consent': True, 'exercise_identity': True},
                            limits=Limits(memory_mib=64, reserve_mib=64, timeout_seconds=5))
        self.assertEqual(1, execution.data['details']['protection']['blocked_count'])
        self.assertGreater(execution.metrics['peak_commit_bytes'], 0)


class ControlledLabEndpointTest(unittest.IsolatedAsyncioTestCase):
    async def test_endpoint_requires_private_auth_consent_and_fixed_fixture(self):
        import httpx
        import main
        with patch.object(main.settings, 'engine_api_secret', 'controlled-lab-test-only'), \
                patch.dict(os.environ, {'AMANLINK_X_RESERVE_MIB': '64', 'AMANLINK_X_LAB_MEMORY_MIB': '64'}):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app, client=('127.0.0.1', 32)),
                                        base_url='http://engine.test') as client:
                payload = {'fixture_id': 'legitimate', 'consent': True, 'exercise_identity': True}
                self.assertEqual(403, (await client.post('/internal/lab/controlled', json=payload)).status_code)
                headers = {'X-Engine-Secret': main.settings.engine_api_secret}
                for invalid in ({**payload, 'consent': False}, {**payload, 'url': 'PRIVATE_URL'},
                                {**payload, 'fixture_id': '../../.env'}):
                    response = await client.post('/internal/lab/controlled', json=invalid, headers=headers)
                    self.assertEqual(422, response.status_code)
                    self.assertNotIn('PRIVATE_URL', response.text)
                response = await client.post('/internal/lab/controlled', json=payload, headers=headers)
                self.assertEqual(200, response.status_code, response.text)
                self.assertEqual(1, response.json()['details']['protection']['dispatch_count'])


if __name__ == '__main__':
    unittest.main()
