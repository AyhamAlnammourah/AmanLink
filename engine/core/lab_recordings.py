"""Metadata-only recordings bound to an original controlled fixture and policy."""
from copy import deepcopy
from datetime import datetime
import hashlib
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from core.controlled_lab import FIXTURE_IDS, POLICY_VERSION, analyze_fixture

ROOT = Path(__file__).resolve().parents[1]


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def policy_digest():
    return hashlib.sha256((ROOT / 'core' / 'controlled_lab.py').read_bytes()).hexdigest()


def capture(fixture_id):
    result = analyze_fixture(fixture_id, True, True)
    recording = {'schema': 'amanlink-lab-recording-v1', 'fixture_id': fixture_id,
                 'fixture_sha256': result['analysis']['rules_sha256'], 'policy_sha256': policy_digest(),
                 'policy_version': POLICY_VERSION, 'capture_origin': 'controlled_simulation',
                 'captured_at': datetime.now(ZoneInfo('Asia/Amman')).isoformat(), 'result': result}
    return {**recording, 'recording_sha256': digest(recording)}


def replay(fixture_id):
    if fixture_id not in FIXTURE_IDS:
        raise ValueError('Unknown controlled fixture')
    path = ROOT / 'lab_recordings' / (fixture_id + '.json')
    if path.stat().st_size > 128 * 1024:
        raise ValueError('Recording limit')
    recording = json.loads(path.read_text(encoding='utf-8'))
    expected = recording.pop('recording_sha256', None)
    fixture_digest = hashlib.sha256((ROOT / 'lab_fixtures' / (fixture_id + '.json')).read_bytes()).hexdigest()
    if digest(recording) != expected or recording.get('schema') != 'amanlink-lab-recording-v1' \
            or recording.get('fixture_id') != fixture_id or recording.get('fixture_sha256') != fixture_digest \
            or recording.get('policy_version') != POLICY_VERSION or recording.get('policy_sha256') != policy_digest() \
            or recording.get('capture_origin') not in ('controlled_simulation', 'real_isolated_execution'):
        raise ValueError('Recording provenance mismatch')
    result = deepcopy(recording['result'])
    result['details']['origin'] = 'recorded_observations'
    result['details']['recording'] = {key: recording[key] for key in
        ('captured_at', 'capture_origin', 'fixture_sha256', 'policy_sha256', 'policy_version')}
    result['details']['recording']['recording_sha256'] = expected
    for item in result['evidence']:
        item['origin'] = 'recorded_observations'
    for item in result['details']['evidence']:
        item['origin'] = 'recorded_observations'
    return result
