import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

from core.resource_limits import (ERRORS, Execution, Limits, MIB, MachineGate, ProcessJob,
                                  ResourceUnavailable, execute, windows_api, worker_environment)


class ResourceConfigurationTest(unittest.TestCase):
    def test_limits_are_finite_and_bounded(self):
        for key, value in [('memory_mib', 63), ('memory_mib', 4096), ('reserve_mib', 0),
                           ('timeout_seconds', float('nan')), ('timeout_seconds', float('inf')),
                           ('input_bytes', .5), ('memory_mib', True), ('output_bytes', 0)]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                Limits(**{key: value})
        with patch.dict(os.environ, {'AMANLINK_X_RESERVE_MIB': 'bad'}):
            with self.assertRaises(ResourceUnavailable):
                Limits.configured()

    def test_environment_is_allowlisted_and_thread_counts_are_one(self):
        with patch.dict(os.environ, {'APP_KEY': 'PRIVATE_APP_KEY', 'ENGINE_API_SECRET': 'PRIVATE_ENGINE_SECRET',
                                     'GEMINI_API_KEY': 'PRIVATE_PROVIDER_KEY', 'PYTHONPATH': 'PRIVATE_PATH'}):
            environment = worker_environment()
        for key in ('APP_KEY', 'ENGINE_API_SECRET', 'GEMINI_API_KEY', 'PYTHONPATH'):
            self.assertNotIn(key, environment)
        self.assertEqual('1', environment['OPENBLAS_NUM_THREADS'])

    def test_unknown_operations_and_oversized_input_never_start_a_worker(self):
        with patch('core.resource_limits.MachineGate') as gate:
            for operation, payload, limits in [('eval("anything")', {}, Limits()),
                                                ('diagnostic', {'value': 'private'}, Limits(input_bytes=2))]:
                with self.assertRaises(ResourceUnavailable) as caught:
                    execute(operation, payload, limits=limits)
                self.assertEqual('invalid_input', caught.exception.code)
            gate.assert_not_called()

    def test_errors_are_bilingual_and_have_separate_availability(self):
        for code in ERRORS:
            detail = ResourceUnavailable(code).detail
            self.assertTrue(detail['en'])
            self.assertTrue(detail['ar'])
            self.assertEqual('unavailable', detail['status'])
            self.assertNotIn('threat_level', detail)


@unittest.skipUnless(os.name == 'nt', 'Requires actual Windows Job Object enforcement')
class WindowsResourceTest(unittest.TestCase):
    def setUp(self):
        self.limits = Limits(memory_mib=64, reserve_mib=64, timeout_seconds=5)

    def assert_process_exited(self, pid):
        api = windows_api()
        handle = api.OpenProcess(0x100000, False, pid)
        if handle:
            try:
                self.assertEqual(0, api.WaitForSingleObject(handle, 2000))
            finally:
                api.CloseHandle(handle)

    def test_actual_allocation_is_measured_and_job_and_pipe_data_are_released(self):
        outcome = execute('diagnostic', {'allocate_mib': 8, 'spawn_child': True}, limits=self.limits)
        self.assertEqual(8 * MIB, outcome.data['allocated_bytes'])
        self.assertFalse(outcome.data['sensitive_environment_present'])
        self.assertGreater(outcome.metrics['peak_commit_bytes'], 8 * MIB)
        self.assertLessEqual(outcome.metrics['peak_commit_bytes'], 64 * MIB)
        self.assertGreater(outcome.metrics['sampled_peak_tree_rss_bytes'], 0)
        self.assertGreater(outcome.metrics['cpu_seconds'], 0)
        self.assertGreaterEqual(outcome.metrics['processes'], 2)
        self.assert_process_exited(outcome.data['pid'])
        self.assert_process_exited(outcome.data['child_pid'])
        self.assertIsInstance(execute('diagnostic', {}, limits=self.limits), Execution)

    def test_os_rejects_allocation_over_commitment_and_gate_is_reusable(self):
        with self.assertRaises(ResourceUnavailable) as caught:
            execute('diagnostic', {'allocate_mib': 128}, limits=self.limits)
        self.assertIn(caught.exception.code, ('memory', 'worker_failed'))
        self.assertEqual(0, execute('diagnostic', {'allocate_mib': 0}, limits=self.limits).data['allocated_bytes'])

    def test_hard_wall_deadline_kills_tree_and_releases_gate(self):
        start = time.monotonic()
        with self.assertRaises(ResourceUnavailable) as caught:
            execute('diagnostic', {'hold_seconds': 10, 'spawn_child': True},
                    limits=Limits(memory_mib=64, reserve_mib=64, timeout_seconds=.5))
        self.assertEqual('timeout', caught.exception.code)
        self.assertLess(time.monotonic() - start, 4)
        execute('diagnostic', {}, limits=self.limits)

    def test_output_limit_is_enforced_during_reading(self):
        with self.assertRaises(ResourceUnavailable) as caught:
            execute('diagnostic', {'result_bytes': 1024 * 1024},
                    limits=Limits(memory_mib=64, reserve_mib=64, output_bytes=128))
        self.assertEqual('output_limit', caught.exception.code)
        execute('diagnostic', {}, limits=self.limits)

    def test_evaluation_worker_preserves_request_scoped_official_entities(self):
        from core.link_identity import entity_context
        from core.evaluation_v2 import evaluate_v2
        samples = [
            {'text': '', 'url': 'http://examplebrand.unrelated.com/verify-login',
             'label': 'potential_threat', 'source': 'authored', 'kind': 'synthetic'},
            {'text': '', 'url': 'https://example.test/library',
             'label': 'no_warning', 'source': 'authored', 'kind': 'synthetic'},
        ]
        baseline = evaluate_v2(samples)
        token = entity_context.set({'status': 'available', 'entities': [{
            'name': 'ExampleBrand', 'official_domains': ['official-example.test'],
            'aliases': ['ExampleBrand'], 'verified_at': '2026-11-17',
        }]})
        try:
            expected = evaluate_v2(samples)
            actual = execute('evaluate_v2', {'samples': samples}, limits=Limits(
                memory_mib=128, reserve_mib=64, timeout_seconds=15)).data
        finally:
            entity_context.reset(token)
        self.assertNotEqual(baseline['rows'], expected['rows'])
        self.assertEqual(expected['rows'], actual['rows'])

    def test_retained_error_traceback_cannot_retain_previous_job_accounting(self):
        retained = []
        try:
            execute('diagnostic', {'allocate_mib': 64, 'hold_seconds': 10},
                    limits=Limits(memory_mib=128, reserve_mib=64, timeout_seconds=1))
        except ResourceUnavailable as error:
            retained.append(error)
        self.assertTrue(retained)
        outcome = execute('diagnostic', {'allocate_mib': 8}, limits=self.limits)
        self.assertLessEqual(outcome.metrics['peak_commit_bytes'], self.limits.memory_mib * MIB)

    def test_low_ram_and_low_system_commitment_reject_before_start(self):
        for physical, commit in [(MIB, 10000 * MIB), (10000 * MIB, MIB)]:
            with patch('core.resource_limits.available_memory', return_value={
                    'available_bytes': physical, 'commit_available_bytes': commit}), \
                    patch('core.resource_limits._run') as run:
                with self.assertRaises(ResourceUnavailable) as caught:
                    execute('diagnostic', {}, limits=self.limits)
                self.assertEqual('memory', caught.exception.code)
                run.assert_not_called()

    def test_gate_rejects_reentry_and_other_process_then_releases(self):
        source = ('from core.resource_limits import MachineGate, ResourceUnavailable\n'
                  'try:\n'
                  '    with MachineGate(): print("acquired")\n'
                  'except ResourceUnavailable as error: print(error.code)\n')
        with MachineGate():
            with self.assertRaises(ResourceUnavailable) as caught:
                with MachineGate():
                    self.fail('Nested acquisition must fail')
            self.assertEqual('busy', caught.exception.code)
            result = subprocess.run([sys.executable, '-B', '-c', source], capture_output=True, timeout=5)
            self.assertEqual(b'busy', result.stdout.strip())
        result = subprocess.run([sys.executable, '-B', '-c', source], capture_output=True, timeout=5)
        self.assertEqual(b'acquired', result.stdout.strip())

    def test_caller_death_closes_job_and_next_dispatch_can_recover(self):
        source = ('from core.resource_limits import execute, Limits\n'
                  'execute("diagnostic", {"hold_seconds":10,"spawn_child":True}, '
                  'limits=Limits(memory_mib=64,reserve_mib=64,timeout_seconds=15))')
        parent = subprocess.Popen([sys.executable, '-B', '-c', source], stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            deadline = time.monotonic() + 4
            while time.monotonic() < deadline:
                try:
                    with MachineGate():
                        pass
                except ResourceUnavailable:
                    break
                time.sleep(.02)
            else:
                self.fail('Caller never acquired its gate')
            parent.kill()
            parent.wait(timeout=3)
            while True:
                try:
                    execute('diagnostic', {}, limits=self.limits)
                    break
                except ResourceUnavailable as error:
                    if error.code != 'busy' or time.monotonic() > deadline + 4:
                        raise
                    time.sleep(.02)
        finally:
            if parent.poll() is None:
                parent.kill()
            parent.wait(timeout=3)


class ResourceEndpointTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        import main
        self.main = main
        credentials = patch.object(main.settings, 'engine_api_secret', 'resource-endpoint-test-only')
        credentials.start()
        self.addCleanup(credentials.stop)

    async def test_private_endpoint_reports_memory_availability_without_input_or_verdict(self):
        import httpx
        payload = {'samples': [
            {'text': 'PRIVATE_CONTROLLED_FIRST', 'url': '', 'label': 'no_warning', 'source': 'authored', 'kind': 'synthetic'},
            {'text': 'PRIVATE_CONTROLLED_SECOND', 'url': '', 'label': 'potential_threat', 'source': 'authored', 'kind': 'synthetic'},
        ]}
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=self.main.app, client=('127.0.0.1', 30)),
                                    base_url='http://engine.test') as client:
            denied = await client.post('/internal/evaluate-v2', json=payload)
            self.assertEqual(403, denied.status_code)
            with patch('core.resource_limits.available_memory', return_value={
                    'available_bytes': 0, 'commit_available_bytes': 0}):
                result = await client.post('/internal/evaluate-v2', json=payload,
                                           headers={'X-Engine-Secret': self.main.settings.engine_api_secret})
            self.assertEqual(503, result.status_code)
            self.assertEqual('resource_memory', result.json()['detail']['code'])
            self.assertEqual('unavailable', result.json()['detail']['status'])
            self.assertNotIn('PRIVATE_CONTROLLED', result.text)
            self.assertNotIn('threat_level', result.text)
            self.assertEqual('5', result.headers['Retry-After'])

    @unittest.skipUnless(os.name == 'nt', 'Actual Windows worker integration')
    async def test_evaluation_runs_real_analyzers_through_bounded_worker(self):
        import httpx
        payload = {'samples': [
            {'text': 'Meeting at the library tomorrow.', 'url': '', 'label': 'no_warning', 'source': 'authored', 'kind': 'synthetic'},
            {'text': 'أرسل لي رمز التحقق الآن', 'url': '', 'label': 'potential_threat', 'source': 'authored', 'kind': 'synthetic'},
        ]}
        with patch.dict(os.environ, {'AMANLINK_X_RESERVE_MIB': '64', 'AMANLINK_X_EVALUATION_MEMORY_MIB': '128'}):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=self.main.app, client=('127.0.0.1', 31)),
                                        base_url='http://engine.test') as client:
                result = await client.post('/internal/evaluate-v2', json=payload,
                                           headers={'X-Engine-Secret': self.main.settings.engine_api_secret})
        self.assertEqual(200, result.status_code, result.text)
        report = result.json()
        self.assertEqual('amanlink-evaluation-v2', report['format'])
        self.assertEqual(2, report['sample_count'])
        self.assertEqual(6, len(report['rows']))
        self.assertNotIn(payload['samples'][0]['text'], result.text)


if __name__ == '__main__':
    unittest.main()
