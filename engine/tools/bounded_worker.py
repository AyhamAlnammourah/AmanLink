"""Trusted pipe-only worker. No operation starts before the parent's input arrives."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.resource_limits import ResourceUnavailable


def run(operation, payload):
    if operation == 'train_apg':
        from core.apg_message_training import train_apg
        return train_apg(payload)
    if operation == 'train_feature_model':
        from core.feature_training import train_feature_cohort
        return train_feature_cohort(payload)
    if operation == 'build_url_features':
        from core.scan_quality import build_url_feature_cohort
        return build_url_feature_cohort(payload['rows'], payload['provenance'])
    if operation == 'scan_quality':
        from core.scan_quality import evaluate_quality
        return evaluate_quality(payload)
    if operation == 'isolated_client':
        from core.isolated_worker import fetch_controlled
        return fetch_controlled(payload)
    if operation == 'train_model':
        from core.model_training import train
        return train(payload)
    if operation == 'evaluate_model':
        from core.model_training import evaluate_experiment
        return evaluate_experiment(payload)
    if operation == 'evaluate_controlled':
        from core.model_training import evaluate_controlled
        return evaluate_controlled(payload)
    if operation == 'compare_model':
        from core.model_training import compare_candidate
        return compare_candidate(payload)
    if operation == 'infer_model':
        from core.local_model import infer
        return infer(payload)
    if operation == 'controlled_lab':
        if payload.get('mode') == 'recorded':
            from core.lab_recordings import replay
            if payload.get('consent') is not True:
                raise ValueError('Consent required')
            return replay(payload['fixture_id'])
        from core.controlled_lab import analyze_fixture
        return analyze_fixture(payload['fixture_id'], payload.get('consent'), payload.get('exercise_identity', False))
    if operation == 'evaluate':
        from core.evaluation import evaluate_dataset
        return evaluate_dataset(payload['samples'], payload['name'], payload['source'])
    if operation == 'evaluate_v2':
        from core.evaluation_v2 import evaluate_v2
        return evaluate_v2(payload['samples'])
    if operation == 'benchmark':
        from core.evaluation import evaluate_bundled_messages
        return evaluate_bundled_messages()
    if operation == 'diagnostic':
        import time
        amount = payload.get('allocate_mib', 8)
        delay = payload.get('hold_seconds', .05)
        if type(amount) is not int or not 0 <= amount <= 128 or not isinstance(delay, (int, float)) or not 0 <= delay <= 10:
            raise ValueError('Invalid diagnostic bounds')
        allocation = bytearray(amount * 1024 * 1024)
        for offset in range(0, len(allocation), 4096):
            allocation[offset] = 1
        child_pid = None
        if payload.get('spawn_child') is True:
            import subprocess
            child = subprocess.Popen([sys.executable, '-I', '-B', '-c', 'import time; time.sleep(10)'],
                                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                     creationflags=subprocess.CREATE_NO_WINDOW, close_fds=True)
            child_pid = child.pid
        time.sleep(delay)
        size = payload.get('result_bytes', 0)
        if type(size) is not int or not 0 <= size <= 2 * 1024 * 1024:
            raise ValueError('Invalid diagnostic bounds')
        return {'allocated_bytes': len(allocation), 'pid': os.getpid(), 'child_pid': child_pid,
                'padding': 'x' * size,
                'sensitive_environment_present': any(key in os.environ for key in
                    ('ENGINE_API_SECRET', 'APP_KEY', 'VIRUSTOTAL_API_KEY', 'GEMINI_API_KEY'))}
    raise ValueError('Unsupported operation')


def main():
    raw = sys.stdin.buffer.read(12 * 1024 * 1024 + 1)
    try:
        if len(raw) > 12 * 1024 * 1024:
            raise ValueError('Input limit')
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise ValueError('Invalid input')
        context = payload.pop('_official_context', None)
        if context is not None:
            from core.link_identity import entity_context, validate_entities
            if not isinstance(context, dict) or context.get('status') not in ('available', 'absent', 'unsupported_schema'):
                raise ValueError('Invalid reference context')
            context['entities'] = validate_entities(context['entities'])
            entity_context.set(context)
        data = run(sys.argv[1], payload)
        result = {'status': 'ok', 'data': data}
    except MemoryError:
        result = {'status': 'error', 'data': 'memory'}
    except ResourceUnavailable as error:
        result = {'status': 'error', 'data': error.code}
    except (ValueError, TypeError, KeyError):
        result = {'status': 'error', 'data': 'invalid_input'}
    except Exception:
        result = {'status': 'error', 'data': 'worker_failed'}
    sys.stdout.buffer.write(json.dumps(result, ensure_ascii=False, allow_nan=False).encode('utf-8'))


if __name__ == '__main__':
    main()
