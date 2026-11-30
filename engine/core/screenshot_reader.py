"""Local OCR. Sanitized pixels reach Windows OCR through a bounded pipe."""
import io
import json
import os
from pathlib import Path
import re
import subprocess

from PIL import Image, ImageOps, UnidentifiedImageError
from core.resource_limits import worker_environment


def screenshot_qr_links(image) -> dict:
    from core.qr_scanner import scan_qr
    # A fresh PNG carries only pixels; worker orientation/metadata handling is shared.
    with Image.new('RGB', image.size) as clean:
        clean.paste(image.convert('RGB'))
        output = io.BytesIO()
        clean.save(output, format='PNG')
    result = scan_qr(output.getvalue())
    details = result['details']
    links = []
    limited = details.get('analysis_status') != 'ok' and (
        details.get('detected_regions', 0) > 0 or details.get('decode_reason') != 'no_readable_code')
    for code in details.get('codes', []):
        item = code['details']
        value = item.get('full_url')
        if item.get('qr_type') != 'URL' or not value or not item.get('reputation_allowed'):
            continue
        if len(value) > 2000 or len(links) >= 5:
            limited = True
            continue
        if value not in links: links.append(value)
    return {'qr_urls': links, 'qr_codes_detected': details.get('total_codes_found', 0),
            'qr_decode_available': bool(details.get('decoder_status')),
            'qr_decode_status': details.get('analysis_status', 'inconclusive'), 'qr_coverage_limited': limited}


def extract_screenshot(image_bytes: bytes, scan_codes=True) -> dict:
    if not image_bytes or len(image_bytes) > 5 * 1024 * 1024:
        raise ValueError('Choose a PNG, JPEG, or WebP screenshot smaller than 5 MB.')
    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            if image.format not in ('PNG', 'JPEG', 'WEBP') or image.width * image.height > 20_000_000 or getattr(image,'is_animated',False):
                raise ValueError('Unsupported image or image dimensions are too large.')
            image = ImageOps.exif_transpose(image).convert('RGB')
            image.info.clear()
            image.thumbnail((2200, 2200))
            qr = screenshot_qr_links(image) if scan_codes else {}
            if os.name != 'nt':
                raise RuntimeError('Local Windows OCR is unavailable on this server. Paste the message text instead.')
            script = Path(__file__).resolve().parents[1] / 'tools' / 'windows_ocr.ps1'
            system_root = os.environ.get('SystemRoot')
            if not system_root or not Path(system_root).is_absolute():
                raise RuntimeError('Local Windows OCR is unavailable on this server. Paste the message text instead.')
            powershell = Path(system_root) / 'System32' / 'WindowsPowerShell' / 'v1.0' / 'powershell.exe'
            with io.BytesIO() as pixels:
                image.save(pixels, format='PNG')
                completed = subprocess.run(
                    [str(powershell), '-NoProfile', '-NonInteractive', '-File', str(script)],
                    input=pixels.getvalue(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=50,
                    env=worker_environment(), creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
                )
            if completed.returncode:
                raise RuntimeError('Local screenshot text extraction is unavailable. Please paste the text instead.')
            candidates = json.loads(completed.stdout.decode('utf-8-sig', errors='replace')).get('candidates', [])
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError):
        raise ValueError('The screenshot could not be read as a supported image.') from None
    except (subprocess.TimeoutExpired, json.JSONDecodeError):
        raise RuntimeError('Screenshot extraction timed out or returned an unreadable result. Try a clearer, smaller crop.') from None
    candidates = [item for item in candidates if item.get('text', '').strip()]
    if not candidates:
        return {'text': '', 'language': None, 'method': 'Windows local OCR', 'warning': 'No readable text was found. Review any decoded QR links and add message text if available.', 'external_services_used': [], **qr}
    arabic = [item for item in candidates if len(re.findall(r'[\u0600-\u06ff]', item['text'])) >= 5]
    preferred = arabic or [item for item in candidates if item['language'] == 'en-US'] or candidates
    best = max(preferred, key=lambda item: len(item['text']))
    return {'text': best['text'][:10000], 'language': best['language'], 'method': 'Windows local OCR', 'warning': 'Review and correct extracted text before analysis. Hidden click targets and sender authenticity cannot be established from a screenshot.', 'external_services_used': [], **qr}
