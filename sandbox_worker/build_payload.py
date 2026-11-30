"""Package an explicit source allowlist for the separately built guest image."""
import argparse
from pathlib import Path
import zipfile

GUEST_FILES = ('engine/core/__init__.py', 'engine/core/controlled_lab.py', 'engine/core/attack_reasoning.py',
               'engine/lab_fixtures/legitimate.json', 'engine/lab_fixtures/cross_origin.json',
               'engine/lab_fixtures/insecure.json')


def build(output):
    root = Path(__file__).resolve().parents[1]
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for relative in GUEST_FILES:
            archive.write(root / relative, relative)
        archive.write(root / 'sandbox_worker' / 'guest.py', 'guest.py')
        archive.write(root / 'sandbox_worker' / 'requirements.txt', 'requirements.txt')
    return len(GUEST_FILES) + 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    print(build(args.output))
