"""Isolated interpreter entry. No application config, environment keys or file output."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.redirect_analysis import observe

if __name__ == '__main__':
    try:
        payload = json.loads(sys.stdin.buffer.read(14000))
        result = observe(payload.get('url'), payload.get('consent'), include_details=payload.get('include_details') is True)
        sys.stdout.write(json.dumps(result, ensure_ascii=True))
    except Exception:
        sys.stdout.write(json.dumps({'status': 'inconclusive', 'reason': 'worker_unavailable', 'hops': [], 'final_registered_domain': None, 'body_bytes_read': 0}))
