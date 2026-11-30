"""Decode only QR symbols; isolate native decoders behind a hard process timeout."""
import json
from pathlib import Path
import subprocess
import sys
import time
from core.resource_limits import worker_environment

MAX_IMAGE_BYTES = 5*1024*1024
MAX_PAYLOADS = 10
HARD_TIMEOUT = 8


def decode_image(data, timeout=HARD_TIMEOUT):
    if not data or len(data) > MAX_IMAGE_BYTES:
        return {'status': 'inconclusive', 'reason': 'image_limit', 'payloads': [], 'detected_regions': 0}
    try:
        worker = Path(__file__).resolve().parents[1] / 'tools' / 'qr_decode_worker.py'
        completed = subprocess.run([sys.executable, '-I', '-B', str(worker)], input=data,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=timeout,
            env=worker_environment(), creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if completed.returncode or len(completed.stdout) > 160000:
            raise ValueError('decoder failed')
        result = json.loads(completed.stdout)
        if result.get('status') not in ('ok', 'inconclusive') or not isinstance(result.get('payloads'), list) or len(result['payloads']) > MAX_PAYLOADS:
            raise ValueError('invalid result')
        if any(not isinstance(item.get('text'), str) or not 0 < len(item['text']) <= 8192 for item in result['payloads']):
            raise ValueError('invalid payload')
        return result
    except subprocess.TimeoutExpired:
        return {'status': 'inconclusive', 'reason': 'decode_timeout', 'payloads': [], 'detected_regions': 0}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {'status': 'inconclusive', 'reason': 'decoder_unavailable', 'payloads': [], 'detected_regions': 0}


def decode_pixels(data):
    """Worker entry point. All buffers are in-memory and metadata-free."""
    import cv2
    import numpy as np
    from PIL import Image, ImageOps
    from core.image_privacy import open_image
    cv2.setNumThreads(1)
    start = time.monotonic()
    with open_image(data, max_bytes=MAX_IMAGE_BYTES) as original:
        oriented = ImageOps.exif_transpose(original)
        try:
            rgb = oriented.convert('RGB')
            try:
                scale = min(1, (2_000_000/(rgb.width*rgb.height))**0.5)
                if scale < 1:
                    rgb.thumbnail((max(1, int(rgb.width*scale)), max(1, int(rgb.height*scale))))
                # Numeric pixels only: no EXIF, ICC, comments or filename enters a decoder.
                pixels = np.array(rgb, dtype=np.uint8, copy=True)
            finally:
                rgb.close()
        finally:
            if oriented is not original: oriented.close()
    gray = cv2.cvtColor(pixels, cv2.COLOR_RGB2GRAY)
    normalized = cv2.normalize(gray, None, 0, 255, cv2.NORM_MINMAX)
    _, threshold = cv2.threshold(normalized, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    variants = [gray, normalized, threshold,
                cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8)).apply(gray),
                cv2.rotate(normalized, cv2.ROTATE_90_CLOCKWISE),
                cv2.rotate(normalized, cv2.ROTATE_180),
                cv2.rotate(normalized, cv2.ROTATE_90_COUNTERCLOCKWISE), cv2.bitwise_not(threshold)]
    if min(gray.shape) < 240:
        variants.insert(1, cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST))
    decoder = cv2.QRCodeDetector()
    status = {'opencv': 'available', 'pyzbar': 'unavailable'}
    decode = None
    try:
        from pyzbar.pyzbar import decode, ZBarSymbol
        status['pyzbar'] = 'available'
    except (ImportError, OSError):
        pass
    found, regions, issues = {}, 0, set()

    def retain(value, source):
        if isinstance(value, bytes):
            try: value = value.decode('utf-8', errors='strict')
            except UnicodeError:
                issues.add('unsupported_encoding'); return
        if not value: return
        if len(value) > 8192:
            issues.add('payload_limit'); return
        if value not in found and len(found) >= MAX_PAYLOADS:
            issues.add('code_limit'); return
        found.setdefault(value, set()).add(source)

    for index, variant in enumerate(variants):
        if time.monotonic()-start > 5:
            issues.add('retry_budget'); break
        if decode is not None:
            try:
                codes = decode(variant, symbols=[ZBarSymbol.QRCODE])
                regions = max(regions, len(codes))
                for code in codes: retain(code.data, 'pyzbar')
            except (OSError, ValueError):
                status['pyzbar'] = 'unavailable'
        try:
            ok, texts, points, _ = decoder.detectAndDecodeMulti(variant)
            if points is not None: regions = max(regions, len(points))
            if ok:
                for text in texts: retain(text, 'opencv')
            if not ok:
                value, points, _ = decoder.detectAndDecode(variant)
                if points is not None: regions = max(regions, 1)
                retain(value, 'opencv')
        except (cv2.error, UnicodeError):
            issues.add('opencv_decode_error')
        # Three independent image variants minimum; retry rotations when regions remain unread.
        if index >= 2 and found and len(found) >= regions:
            break
    if regions > len(found): issues.add('unread_regions')
    if not found: issues.add('no_readable_code')
    return {'status': 'inconclusive' if issues else 'ok', 'reason': next(iter(sorted(issues)), None),
            'issues': sorted(issues), 'payloads': [{'text': value, 'decoders': sorted(sources)} for value, sources in found.items()],
            'detected_regions': regions, 'decoders': status, 'metadata_stripped': True}
