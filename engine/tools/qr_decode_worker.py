"""Trusted decoder worker; stdin/stdout are private request pipes, not logs."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.qr_decode import decode_pixels, MAX_IMAGE_BYTES

try:
    data = sys.stdin.buffer.read(MAX_IMAGE_BYTES+1)
    result = decode_pixels(data)
except Exception:
    result = {'status': 'inconclusive', 'reason': 'image_invalid', 'payloads': [], 'detected_regions': 0}
sys.stdout.buffer.write(json.dumps(result, ensure_ascii=True).encode('ascii'))
