"""Version the executable local analysis sources, not credentials or user input."""
from datetime import datetime, timezone
from functools import lru_cache
from hashlib import sha256
from pathlib import Path


def _rule_paths():
    root = Path(__file__).resolve().parent.parent
    paths = sorted((root / 'core').glob('*.py')) + sorted((root / 'external').glob('*.py')) + [root / 'main.py']
    paths += [root / 'data' / name for name in ('link_rules.json', 'message_rules.json', 'confusables.txt', 'confusables.provenance.json')]
    paths += [root / 'tools' / 'qr_decode_worker.py', root / 'tools' / 'directory_health_worker.py']
    paths += sorted((root/'data'/'local_packs').glob('*.json'))+[root/'data'/'vishing_rules.json']
    return root, paths


def rules_digest() -> str:
    root, paths = _rule_paths()
    signature = tuple((str(path), path.stat().st_mtime_ns, path.stat().st_size) for path in paths)
    return _digest_files(str(root), signature)


@lru_cache(maxsize=4)
def _digest_files(root, signature):
    root = Path(root)
    digest = sha256()
    for filename, _, _ in signature:
        path = Path(filename)
        digest.update(path.relative_to(root).as_posix().encode())
        digest.update(b'\0' + path.read_bytes().replace(b'\r\n', b'\n') + b'\0')
    return digest.hexdigest()


def analysis_provenance() -> dict:
    return {'schema_version': 1, 'engine_release': '2026.11.08', 'rules_sha256': rules_digest(),
            'analyzed_at': datetime.now(timezone.utc).isoformat(),
            'scope': 'Local analysis source fingerprint; external provider models and live reputation data can change independently.'}
