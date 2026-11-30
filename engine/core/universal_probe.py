"""Local routing facts only. Never contact providers, execute content, or retain inputs."""
import io
import re
from PIL import Image, ImageOps
from core.file_signatures import inspect_signature
from core.file_archives import inspect_zip
from core.qr_decode import decode_image
from core.screenshot_reader import extract_screenshot
from core.target_analyzer import parse_target

HEADER = re.compile(r'^(From|To|Subject|Received|Return-Path|Authentication-Results|Message-ID|MIME-Version|DKIM-Signature):', re.I | re.M)


def text_facts(text):
    text = text.strip()
    if not text or len(text) > 10000:
        raise ValueError('input_limit')
    head = re.split(r'\r?\n\r?\n', text[:2048], maxsplit=1)[0]
    headers = {h.lower() for h in HEADER.findall(head)}
    identity = bool(headers & {'from', 'received', 'return-path', 'authentication-results'})
    single = not any(char.isspace() for char in text)
    active = text.lower().startswith('javascript:') or bool(re.match(r'^data:[^\s,]*,', text, re.I))
    explicit = text.lower().startswith(('http://', 'https://'))
    target = None
    if single and not active and (explicit or any(mark in text for mark in '.:')):
        try:
            target = parse_target(text)
        except ValueError:
            pass
    valid = bool(target and (explicit or target.address or target.registered_domain))
    bare = bool(valid and target.kind == 'domain')
    filename_like = bare and target.host.endswith(('.zip', '.mov'))
    address_like = single and '@' not in text and ('.' in text.rstrip('.') or '://' in text or text.startswith('['))
    ambiguous = bool(address_like and not (valid or active))
    route = ('ambiguous' if identity or filename_like or ambiguous else
             'link' if active else 'target' if valid else 'message')
    return {'single_url': valid, 'bare_domain': bare, 'headers': len(headers), 'email_headers': identity and len(headers) >= 2,
            'ambiguous_headers': identity and len(headers) == 1, 'ambiguous_address': ambiguous,
            'filename_like_domain': filename_like, 'route': route}


def _image_contradiction(data, fmt):
    if fmt == 'PNG':
        offset = 8
        for _ in range(512):
            if offset + 12 > len(data): return True
            size = int.from_bytes(data[offset:offset+4], 'big')
            kind = data[offset+4:offset+8]
            offset += size + 12
            if offset > len(data): return True
            if kind == b'IEND': return bool(data[offset:].strip())
        return True
    if fmt == 'WEBP': return int.from_bytes(data[4:8], 'little') + 8 != len(data)
    if fmt == 'GIF': return not data.endswith(b';')
    if fmt == 'JPEG':
        end = data.rfind(b'\xff\xd9')
        return end < 0 or bool(data[end+2:].strip())
    return False


def probe_path(path):
    with open(path, 'rb') as stream:
        return probe_stream(stream)


def probe_stream(stream, *, qr_only=False):
    stream.seek(0, 2); size = stream.tell(); stream.seek(0)
    if not 0 < size <= 16*1024*1024: raise ValueError('file_limit')
    prefix = stream.read(2048)
    archive = inspect_zip(stream) if prefix.startswith((b'PK\x03\x04', b'PK\x05\x06', b'PK\x07\x08')) else None
    signature = inspect_signature(prefix, archive['root_names'] if archive else None)
    # Initial signature input remains 2 KiB; this is a bounded offset check,
    # not a request to read/execute the remaining executable bytes.
    if prefix.startswith(b'MZ') and len(prefix) >= 64:
        pe_offset = int.from_bytes(prefix[60:64], 'little')
        if 64 <= pe_offset <= size-4:
            stream.seek(pe_offset)
            if stream.read(4) == b'PE\0\0':
                signature = {'kind':'Windows executable','mime':'application/vnd.microsoft.portable-executable','extensions':['.exe','.dll','.scr'],'executable':True}
    facts = {'kind': signature['kind'], 'mime': signature['mime'], 'executable': signature['executable'],
             'extensions': signature['extensions'], 'unknown': not bool(signature['extensions']), 'image': False,
             'structure_mismatch': False, 'archive_limited': bool(archive and archive['status'] != 'ok'),
             'reject_archive': bool(archive and set(archive['limits_reached']) & {'nesting_limit','entry_count_limit','directory_limit','member_size_limit','expanded_size_limit','compression_ratio_limit','inspection_timeout'}),
             'text': '', 'payloads': [], 'ocr_status': 'not_applicable', 'qr_status': 'not_applicable', 'coverage_limited': False}
    if signature['mime'] not in ('image/png','image/jpeg','image/webp','image/gif'): return facts
    if size > 5*1024*1024:
        if qr_only:
            return {**facts, 'coverage_limited': True, 'qr_status': 'size_limit'}
        raise ValueError('image_limit')
    stream.seek(0); data = stream.read(5*1024*1024+1)
    try:
        with Image.open(io.BytesIO(data)) as check:
            if check.width*check.height > 20_000_000: raise ValueError('image_limit')
            fmt = check.format
            if getattr(check, 'is_animated', False):
                facts.update(coverage_limited=True, ocr_status='unsupported_animation', qr_status='unsupported_animation')
                return facts
            check.verify()
        if _image_contradiction(data, fmt):
            facts['structure_mismatch'] = True
            return facts
        with Image.open(io.BytesIO(data)) as source:
            oriented = ImageOps.exif_transpose(source)
            try:
                with oriented.convert('RGB') as rgb:
                    rgb.thumbnail((2200, 2200))
                    with Image.new('RGB', rgb.size) as clean:
                        clean.paste(rgb)
                        while True:
                            output = io.BytesIO(); clean.save(output, format='PNG'); pixels = output.getvalue()
                            if len(pixels) <= 5*1024*1024: break
                            if max(clean.size) <= 512: raise ValueError('image_limit')
                            clean.thumbnail((int(clean.width*.75), int(clean.height*.75)))
            finally:
                if oriented is not source: oriented.close()
    except ValueError:
        raise
    except Exception:
        facts.update(structure_mismatch=True, coverage_limited=True, ocr_status='corrupt', qr_status='corrupt')
        return facts
    decoded = decode_image(pixels)
    facts.update(image=True, payloads=[item['text'] for item in decoded['payloads']],
                 qr_status='ok' if decoded['payloads'] else decoded.get('reason', 'unavailable'),
                 coverage_limited=decoded.get('reason') not in (None, 'no_readable_code'))
    if qr_only:
        return {**facts, 'decoded_qr': decoded}
    try:
        ocr = extract_screenshot(pixels, scan_codes=False)
        facts.update(text=ocr.get('text', '')[:10000], ocr_status='ok')
        if len(ocr.get('text', '')) >= 10000: facts['coverage_limited'] = True
    except Exception:
        facts.update(ocr_status='unavailable', coverage_limited=True)
    return facts
