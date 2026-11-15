"""Bounded static file inspection. Never execute, render, mount or upload bytes."""
import hashlib
import io
import os
import tempfile

from core.file_archives import Budget, RISKY, inspect_zip
from core.file_pdf import inspect_pdf
from core.file_signatures import inspect_signature
from core.models import ThreatLevel, build_response

MAX_FILE_SIZE = 16 * 1024 * 1024
CHUNK_SIZE = 64 * 1024


def scan_file(file_bytes: bytes, filename: str, declared_mime=None) -> dict:
    """Compatibility entry point; owns and closes an anonymous temporary file."""
    if not file_bytes or len(file_bytes) > MAX_FILE_SIZE:
        return invalid_size()
    with tempfile.TemporaryFile(mode='w+b') as stream:
        stream.write(file_bytes)
        stream.seek(0)
        return scan_stream(stream, filename, declared_mime)


def scan_file_path(path, filename, declared_mime=None):
    """Caller owns path lifetime; all opened handles are closed before return."""
    with open(path, 'rb') as stream:
        return scan_stream(stream, filename, declared_mime)


def invalid_size():
    return response([finding('invalid_size', 'File size invalid', 'حجم ملف غير صالح',
        'Choose a nonempty file no larger than 16 MiB; the file was not fully analyzed.',
        'اختر ملفًا غير فارغ لا يتجاوز 16 ميبيبايت؛ لم يُحلّل الملف كاملًا.', 'use_caution')],
        {'inspection_status': 'inconclusive', 'size_valid': False})


def finding(signal, label, label_ar, en, ar, severity='no_warning', source='Bounded local static inspection'):
    return {'signal': signal, 'label': label, 'label_ar': label_ar, 'explanation': {'en': en, 'ar': ar},
            'source': source, 'severity': severity}


def response(evidence, details):
    levels = {item['severity'] for item in evidence}
    level = 'potential_threat' if 'potential_threat' in levels else 'use_caution' if 'use_caution' in levels else 'no_warning'
    en = 'Review the static findings before opening; this limited rule-based check does not execute files or guarantee safety.'
    ar = 'راجع مؤشرات الفحص الساكن قبل الفتح؛ هذا فحص محدود قائم على قواعد، لا ينفّذ الملفات ولا يضمن الأمان.'
    if details['inspection_status'] == 'inconclusive':
        en = 'Some file checks are inconclusive or unavailable; review the observed findings before opening.'
        ar = 'بعض فحوص الملف غير حاسمة أو غير متاحة؛ راجع المؤشرات الملحوظة قبل الفتح.'
    result = build_response('file', ThreatLevel(level), en, details=details)
    result.update(summary_ar=ar, evidence=evidence, lookup_status=details['inspection_status'])
    result['indicators'] = [{**item, 'detail': item['explanation']['en']} for item in evidence]
    return result


def apply_reputation(result, lookup):
    """Merge provider observations without treating no report as a clean file."""
    details = result['details']
    details.setdefault('local_inspection_status', details['inspection_status'])
    details['reputation'] = lookup
    details['external_apis_used'] = ['virustotal'] if lookup.get('attempted') else []
    if lookup['status'] == 'reported':
        stats = lookup['stats']
        level = 'potential_threat' if stats['malicious'] else 'use_caution' if stats['suspicious'] else 'no_warning'
        item = finding('vt_report', 'VirusTotal report observations', 'ملاحظات تقرير VirusTotal',
            f"Reported vendors: malicious={stats['malicious']}, suspicious={stats['suspicious']}, harmless={stats['harmless']}, undetected={stats['undetected']}. This is not a guarantee or independently confirmed malware.",
            f"نتائج المزوّدين المبلّغ عنها: ضار={stats['malicious']}، مشتبه={stats['suspicious']}، غير ضار={stats['harmless']}، غير مكتشف={stats['undetected']}. ليست ضمانًا أو إثباتًا مستقلًا للضرر.", level, 'https://www.virustotal.com/')
    else:
        details['inspection_status'] = 'inconclusive'
        item = finding('vt_unavailable', 'VirusTotal lookup inconclusive', 'استعلام VirusTotal غير حاسم',
            'No usable reputation conclusion is available. A missing report, error, or absent consent never establishes that the file is clean.',
            'لا يتوفر استنتاج سمعة قابل للاستخدام. غياب التقرير أو الخطأ أو عدم الموافقة لا يثبت سلامة الملف.',
            'use_caution', 'https://www.virustotal.com/')
    return response(result['evidence'] + [item], details)


def scan_stream(stream, filename, declared_mime=None):
    digest, size, prefix = hashlib.sha256(), 0, b''
    while True:
        chunk = stream.read(CHUNK_SIZE)
        if not chunk:
            break
        size += len(chunk)
        if size > MAX_FILE_SIZE:
            return invalid_size()
        digest.update(chunk)
        if len(prefix) < CHUNK_SIZE:
            prefix += chunk[:CHUNK_SIZE-len(prefix)]
    if not size:
        return invalid_size()
    name = str(filename).replace('\\', '/').rsplit('/', 1)[-1].rstrip(' .')
    ext = os.path.splitext(name.casefold())[1][:32]
    evidence = []
    def add(*args, **kwargs):
        evidence.append(finding(*args, **kwargs))
    budget = Budget()
    archive = None
    if prefix.startswith((b'PK\x03\x04', b'PK\x05\x06', b'PK\x07\x08')):
        stream.seek(0)
        archive = inspect_zip(stream, budget)
    signature = inspect_signature(prefix, archive['root_names'] if archive else None)
    details = {'sha256': digest.hexdigest(), 'file_size_bytes': size, 'file_extension': ext,
               'size_valid': True, 'inspection_status': 'ok', 'detected_mime': signature['mime'],
               'detected_kind': signature['kind'], 'signature_executable': signature['executable'],
               'reputation': {'status': 'not_requested'}, 'external_apis_used': [],
               'signature_limitations': 'Bounded signature/token checks, not full format validation or malware execution analysis.'}
    add('sha256', 'SHA-256 computed locally', 'حُسبت SHA-256 محليًا',
        'SHA-256 and size were computed from the received bytes; only the hash can be sent for a consented lookup.',
        'حُسبت SHA-256 والحجم من البايتات المستلمة؛ يمكن إرسال التجزئة فقط لاستعلام وافقت عليه.')
    if signature['executable'] or ext in RISKY or ext in {'.docm', '.xlsm', '.pptm', '.xlam', '.dotm', '.xlsb'}:
        add('risky_type', 'Code-capable or active file type', 'نوع ملف قابل للتنفيذ أو نشط',
            'The extension or signature indicates code, scripting, shortcut, disk-image or macro capability; this alone is not proof of malware.',
            'يشير الامتداد أو التوقيع إلى قابلية تنفيذ أو برمجة نصية أو اختصار أو صورة قرص أو ماكرو؛ لا يثبت ذلك وحده الضرر.', 'use_caution')
    mismatch = bool(signature['extensions'] and ext not in signature['extensions'])
    details['extension_mismatch'] = mismatch
    if mismatch:
        add('extension_mismatch', 'Content and extension mismatch', 'اختلاف المحتوى والامتداد',
            'The recognized magic bytes do not match the filename extension; verify the source before opening.',
            'لا تتوافق البايتات التعريفية المعروفة مع امتداد الاسم؛ تحقّق من المصدر قبل الفتح.',
            'potential_threat' if signature['executable'] else 'use_caution')
    parts = name.casefold().split('.')
    disguised = len(parts) > 2 and ext in RISKY and any('.'+part in {'.pdf', '.doc', '.docx', '.xls', '.xlsx', '.jpg', '.png', '.txt'} for part in parts[1:-1])
    details['double_extension'] = disguised
    if disguised:
        add('double_extension', 'Disguised active filename', 'اسم قد يخفي نوعًا نشطًا',
            'A document or image extension precedes a risky final extension; multiple dots alone are not a warning.',
            'يسبق امتداد مستند أو صورة امتدادًا نهائيًا خطِرًا؛ لا تُعد النقاط المتعددة وحدها تحذيرًا.', 'potential_threat')
    # MIME is an untrusted declaration; retain only syntactically valid type/subtype.
    import re
    declared = str(declared_mime or '').split(';', 1)[0].strip().lower()
    if re.fullmatch(r'[a-z0-9!#$&^_.+-]+/[a-z0-9!#$&^_.+-]+', declared) and len(declared) < 150:
        details['declared_mime'] = declared
        compatible = {signature['mime'].lower(), 'application/octet-stream'}
        if archive:
            compatible |= {'application/zip', 'application/x-zip-compressed'}
            if ext == '.docm':
                compatible.add('application/vnd.ms-word.document.macroenabled.12')
            if ext == '.xlsm':
                compatible.add('application/vnd.ms-excel.sheet.macroenabled.12')
            if ext == '.pptm':
                compatible.add('application/vnd.ms-powerpoint.presentation.macroenabled.12')
        details['mime_mismatch'] = declared not in compatible and signature['mime'] != 'application/octet-stream'
        if details['mime_mismatch']:
            add('mime_mismatch', 'Declared MIME differs from bytes', 'اختلاف MIME المصرّح به عن البايتات',
                'The untrusted upload MIME does not agree with the recognized signature.',
                'لا يتوافق نوع MIME المصرّح به وغير الموثوق مع التوقيع المعروف.', 'use_caution')
    if not signature['extensions']:
        details['inspection_status'] = 'inconclusive'
        add('signature_unavailable', 'Signature coverage limited', 'تغطية التواقيع محدودة',
            'No supported signature verified this format; no absence of malware can be inferred.',
            'لم يتحقق توقيع مدعوم من هذا النوع؛ لا يمكن استنتاج خلوه من البرمجيات الخبيثة.', 'use_caution')
    if archive:
        archive.pop('root_names', None)
        details['archive'] = archive
        if archive['status'] == 'inconclusive':
            details['inspection_status'] = 'inconclusive'
            add('archive_incomplete', 'Archive inspection incomplete', 'فحص الأرشيف غير مكتمل',
                'Encryption, unsupported compression, corruption or a safety budget prevented complete ZIP inspection; this is not proof of a zip bomb.',
                'منع التشفير أو ضغط غير مدعوم أو تلف أو حدود السلامة اكتمال فحص ZIP؛ لا يثبت ذلك وجود قنبلة ضغط.', 'use_caution')
        if archive['vba_project_parts']:
            add('office_vba', 'OOXML VBA project part present', 'وجود جزء مشروع VBA في OOXML',
                'An Office ZIP package contains a named vbaProject.bin part; its code was not executed or validated.',
                'تحتوي حزمة Office بصيغة ZIP جزءًا باسم vbaProject.bin؛ لم تُنفّذ شيفرته أو تُتحقق صحتها.', 'use_caution')
        if archive['risky_members'] or archive['unsafe_paths']:
            add('archive_risky_members', 'Archive member caution', 'تنبيه بشأن عناصر الأرشيف',
                'Risky member extensions or unsafe-looking paths were observed; no paths were extracted and member programs were not executed.',
                'لوحظت امتدادات عناصر خطرة أو مسارات تبدو غير آمنة؛ لم تُستخرج المسارات ولم تُنفّذ البرامج.', 'use_caution')
    elif signature['mime'] == 'application/pdf':
        stream.seek(0)
        pdf = inspect_pdf(stream.read(MAX_FILE_SIZE+1), budget)
        details['pdf'] = pdf
        if pdf['status'] != 'ok':
            details['inspection_status'] = 'inconclusive'
            add('pdf_incomplete', 'PDF inspection incomplete', 'فحص PDF غير مكتمل',
                'PDF structure, encryption, stream filters or inspection limits prevent complete token inspection.',
                'تمنع بنية PDF أو تشفيره أو مرشحات تدفقه أو حدود الفحص اكتمال تحليل الرموز.', 'use_caution')
        if pdf['javascript']:
            add('pdf_javascript', 'PDF JavaScript marker', 'مؤشر JavaScript في PDF',
                'Structural JavaScript/JS name tokens were observed; scripts were not run and may be legitimate.',
                'لوحظت رموز أسماء بنيوية لـJavaScript أو JS؛ لم تُشغّل البرامج النصية وقد تكون مشروعة.', 'use_caution')
        if pdf['embedded_files']:
            add('pdf_embedded', 'PDF embedded-file marker', 'مؤشر ملف مضمّن في PDF',
                'Embedded-file structural markers were observed; embedded contents were not extracted or executed.',
                'لوحظت مؤشرات بنيوية لملفات مضمّنة؛ لم تُستخرج محتوياتها أو تُنفّذ.', 'use_caution')
    elif signature['mime'] in {'application/x-7z-compressed', 'application/vnd.rar', 'application/gzip', 'application/x-tar', 'application/x-iso9660-image', 'application/x-ole-storage'}:
        details['inspection_status'] = 'inconclusive'
        details['archive'] = {'format': signature['kind'], 'status': 'inconclusive', 'encrypted': None, 'limits_reached': ['format_unsupported']}
        add('container_unsupported', 'Container internals unavailable', 'محتويات الحاوية غير متاحة للفحص',
            'This container was recognized, but its internals or encryption cannot be inspected by the supported checks.',
            'تعرّف الفحص إلى الحاوية، لكن الفحوص المدعومة لا تحلل محتوياتها أو تشفيرها.', 'use_caution')
    return response(evidence, details)

