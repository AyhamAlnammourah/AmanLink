"""Fetch the complete public APG augmentation corpus for local training."""
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import monotonic

import httpx

from core.apg_message_model import APG_REVISION, MODEL_PATH
from core.apg_message_training import FILES
from core.resource_limits import execute, ResourceUnavailable

BASE_URL = ('https://raw.githubusercontent.com/hashme-husban/APG-Arabic-Phishing-Guard/'
            + APG_REVISION + '/data/raw/synthetic_datasets/')


def download_corpus():
    files = {}
    deadline = monotonic() + 120
    with httpx.Client(timeout=15, follow_redirects=False) as client:
        for name in FILES:
            body = bytearray()
            with client.stream('GET', BASE_URL + name) as response:
                response.raise_for_status()
                for chunk in response.iter_bytes(chunk_size=8192):
                    body.extend(chunk)
                    if len(body) > 1024 * 1024 or monotonic() >= deadline:
                        raise ValueError('APG download limit reached')
            files[name] = body.decode('utf-8')
    return files


def install(bundle, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(mode='w', encoding='utf-8', dir=destination.parent, delete=False) as model_file:
            temporary = Path(model_file.name)
            json.dump(bundle, model_file, ensure_ascii=True, allow_nan=False, separators=(',', ':'))
        temporary.replace(destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    try:
        outcome = execute('train_apg', {'files': download_corpus()})
        bundle = {**outcome.data, 'resource_metrics': outcome.metrics}
        install(bundle, MODEL_PATH)
    except ResourceUnavailable as error:
        raise SystemExit(f'APG training unavailable ({error.code}). / تعذّر تدريب نموذج APG.') from None
    except (httpx.HTTPError, ValueError, OSError):
        raise SystemExit('APG source fetch or artifact installation failed. / تعذّر جلب بيانات APG أو تثبيت النموذج.') from None
    print(json.dumps({'artifact_sha256': bundle['artifact_sha256'], 'report': bundle['report'],
                      'resource_metrics': bundle['resource_metrics']}, indent=2))


if __name__ == '__main__':
    main()
