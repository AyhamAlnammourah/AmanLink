"""Project engine output into report sections without inventing observations."""
from .target_report import provider_ratio


SCAN_LABELS = {
    'status': ('Scan result', 'نتيجة الفحص'),
    'no_verdict': ('No safety verdict is available', 'لا يتوفر حكم على الأمان'),
    'back': ('Back to this tool', 'العودة إلى الأداة'),
    'coverage': ('Check coverage', 'تغطية الفحوص'),
    'evidence': ('Why this result', 'لماذا ظهرت هذه النتيجة؟'),
    'technical': ('Technical details', 'تفاصيل تقنية'),
    'incomplete': ('Some checks were inconclusive or unavailable.', 'بعض الفحوص غير حاسمة أو غير متاحة.'),
    'automatic_limit': ('Automatic file inspection had limited coverage.', 'كانت تغطية التعرّف التلقائي على الملف محدودة.'),
    'flagged': ('flagged reports', 'تقارير تحمل تحذيرًا'),
    'code': ('Code', 'الرمز'),
    'file': ('Observed file properties', 'خصائص الملف المرصودة'),
    'size': ('Size in bytes', 'الحجم بالبايت'),
    'mime': ('Type detected from content', 'النوع المكتشف من المحتوى'),
    'extension': ('Filename extension', 'امتداد الملف'),
    'archive': ('Archive inspection', 'فحص الأرشيف'),
    'entries': ('Entries inspected', 'العناصر المفحوصة'),
    'expanded': ('Expanded bytes observed', 'البايتات المرصودة بعد فك الضغط'),
    'archive_status': ('Inspection status', 'حالة الفحص'),
    'message': ('Message analysis scope', 'نطاق تحليل الرسالة'),
    'message_text_check': ('Message wording', 'صياغة الرسالة'),
    'message_text_method': ('Checked with local rules', 'فُحصت بالقواعد المحلية'),
    'message_apg': ('Local APG model', 'نموذج APG المحلي'),
    'message_no_links': ('The message contains no visible links. Its wording can still trigger a warning.',
                         'لم يظهر رابط في الرسالة. قد تستدعي صياغتها تحذيرًا بحد ذاتها.'),
    'email': ('Email analysis scope', 'نطاق تحليل البريد'),
    'links_found': ('Links found', 'الروابط التي عُثر عليها'),
    'links_analyzed': ('Links analyzed locally', 'الروابط التي حُلّلت محليًا'),
    'headers': ('Received headers in the uploaded file', 'ترويسات Received في الملف المرفوع'),
    'auth_headers': ('Authentication-Results headers', 'ترويسات Authentication-Results'),
    'header_claims': ('Reported authentication', 'المصادقة المبلّغ عنها'),
    'crypto': ('Verification of this email', 'التحقق من هذه الرسالة'),
    'destinations': ('Hosts found in the message', 'المضيفون الواردون في الرسالة'),
    'link': ('Address inspected locally', 'العنوان المفحوص محليًا'),
    'host': ('Host', 'المضيف'),
    'scheme': ('Protocol', 'البروتوكول'),
    'link_scope': ('The local link scan does not visit the destination.', 'الفحص المحلي للرابط لا يفتح الوجهة.'),
    'counts': ('Evidence items', 'عدد الأدلة'),
    'schema': ('Analysis schema', 'نسخة مخطط التحليل'),
    'image_title': ('Image metadata inspection', 'فحص بيانات الصورة الوصفية'),
    'image_explanation': ('These are image properties and metadata observations. This check does not issue a safety verdict.',
                          'هذه خصائص للصورة وملاحظات على بياناتها الوصفية. لا يصدر هذا الفحص حكمًا على الأمان.'),
    'image_info': ('Image properties', 'خصائص الصورة'),
    'format': ('Format', 'الصيغة'),
    'dimensions': ('Dimensions', 'الأبعاد'),
    'image_empty': ('No metadata fields were reported.', 'لم تُرصد حقول بيانات وصفية.'),
    'clean': ('Resubmit the original in Image privacy to download a clean PNG.',
              'أعد رفع الصورة في أداة خصوصية الصور لتنزيل نسخة PNG منظّفة.'),
}

RESULT_STATES = {
    'present_untrusted': ('Present, origin unverified', 'موجودة دون توثيق مصدرها'),
    'not_assessed': ('Could not be assessed', 'تعذّر التقييم'),
    'not_performed': ('Not performed', 'لم يُجرَ'),
}
PROVIDERS = {'safe_browsing': 'Google Safe Browsing', 'virustotal': 'VirusTotal'}
INCOMPLETE = {'error', 'unavailable', 'inconclusive', 'pending', 'not_configured', 'invalid', 'not_run', 'partial'}


def report_labels(locale):
    index = 1 if locale == 'ar' else 0
    return {key: translations[index] for key, translations in SCAN_LABELS.items()}


def mapping(value):
    return value if isinstance(value, dict) else {}


def rows(value):
    return value if isinstance(value, list) else []


def report_checks(result, states, locale):
    details = mapping(result.get('details'))
    kind = result.get('scan_type')
    checks = []

    def append(source, state, code=None, counts=None):
        if isinstance(state, str) and state in states:
            checks.append({'source': PROVIDERS.get(source, source), 'state': state, 'status': states[state][locale],
                           'code': code, 'ratio': provider_ratio({'status': state, 'vendor_counts': counts})})

    for raw in rows(details.get('reputation_checks')):
        check = mapping(raw)
        source, code = check.get('source'), check.get('code_index')
        if isinstance(source, str) and source in PROVIDERS:
            append(source, check.get('status'), code if type(code) is int and code > 0 else None,
                   check.get('vendor_counts'))
    # A QR containing only text, Wi-Fi or an unreadable image has no URL reputation to check.
    codes = rows(details.get('codes')) if 'codes' in details else [result]
    url_codes = [index for index, code in enumerate(codes, 1)
                 if mapping(mapping(code).get('details')).get('reputation_allowed') is True]
    if kind == 'link' or (kind == 'qr' and url_codes):
        expected_codes = url_codes if kind == 'qr' and checks else [None]
        observed = {(check['source'], check['code']) for check in checks}
        for code in expected_codes:
            for source, display in PROVIDERS.items():
                if (display, code) not in observed:
                    append(source, 'not_run' if details.get('user_consent') is True else 'not_requested', code)
    elif kind == 'file':
        lookup = mapping(details.get('reputation'))
        state = lookup.get('status', 'not_run' if details.get('user_consent') is True else 'not_requested')
        if lookup.get('reason') == 'not_configured' and state == 'unavailable':
            state = 'not_configured'
        append('virustotal', state, counts=lookup.get('stats'))
    elif kind == 'message':
        for key, name in (('gemini', 'Gemini'), ('cloudflare_workers_ai', 'Cloudflare Workers AI')):
            state = mapping(details.get(key)).get('status')
            append(name, 'reported' if state == 'ok' else state)
        append(report_labels(locale)['message_apg'], mapping(details.get('apg_message_model')).get('status'))
    elif kind == 'email':
        dns = mapping(details.get('dns'))
        for label in ('SPF', 'DMARC'):
            append(label, mapping(dns.get(label.lower())).get('status'))
    return checks


def report_sections(result, locale, states):
    details = mapping(result.get('details'))
    kind = result.get('scan_type')
    labels = report_labels(locale)
    output = []

    def group(title, values, *, note=None, entries=None):
        facts = [(labels[key], value) for key, value in values
                 if (type(value) is int and value >= 0) or (isinstance(value, str) and value)]
        if facts or note or entries:
            output.append({'key': title, 'title': labels[title], 'facts': facts, 'note': note, 'entries': entries})

    def state(value):
        if not isinstance(value, str):
            return None
        if value == 'ok':
            value = 'completed'
        if value in RESULT_STATES:
            return RESULT_STATES[value][locale == 'ar']
        return states.get(value, {}).get(locale)

    if kind == 'file':
        group('file', [('size', details.get('file_size_bytes')), ('mime', details.get('detected_mime')),
                       ('extension', details.get('file_extension'))])
        archive = mapping(details.get('archive'))
        group('archive', [('archive_status', state(archive.get('status'))), ('entries', archive.get('entries')),
                          ('expanded', archive.get('expanded_bytes'))])
    elif kind in {'message', 'email'}:
        data = mapping(details.get('email_metadata')) if kind == 'email' else details
        facts = [(key, data.get(key)) for key in ('links_found', 'links_analyzed')]
        note = None
        if kind == 'message':
            text_present = data.get('text_checked') is not False
            if text_present and data.get('links_found') == data.get('links_analyzed') == 0:
                facts = []
                note = labels['message_no_links']
            if text_present and data.get('analysis_status') == 'ok':
                facts.insert(0, ('message_text_check', labels['message_text_method']))
        else:
            facts += [('headers', data.get('received_count')), ('auth_headers', data.get('authentication_results_count')),
                      ('header_claims', state(data.get('header_claims_status'))),
                      ('crypto', state(data.get('cryptographic_verification_status')))]
            note = mapping(mapping(mapping(details.get('authentication_assessment')).get(
                'cryptographic_verification')).get('explanation')).get(locale)
        group(kind, facts, note=note)
        if kind == 'message':
            hosts = [mapping(item).get('host') for item in rows(details.get('links'))]
            unique = list(dict.fromkeys(host for host in hosts if isinstance(host, str) and host))
            group('destinations', [], entries=unique[:5])
    elif kind == 'link':
        group('link', [('host', details.get('host')), ('scheme', details.get('scheme'))], note=labels['link_scope'])
    return output


def build_scan_report(result, locale, states):
    details = mapping(result.get('details'))
    verdict_available = details.get('verdict_available') is not False
    evidence = []
    for item in rows(result.get('evidence')):
        explanation = mapping(item.get('explanation'))
        if all(isinstance(explanation.get(lang), str) and explanation[lang].strip() for lang in ('en', 'ar')) and item.get('signal') and item.get('source'):
            evidence.append(item)
    checks = report_checks(result, states, locale)
    incomplete = (any(value in INCOMPLETE for value in (details.get('analysis_status'), details.get('inspection_status'),
                                                       details.get('lookup_status')) if isinstance(value, str))
                  or any(check['state'] in INCOMPLETE for check in checks))
    return {'tone': result['threat_level'] if verdict_available else 'inconclusive',
            'evidence': evidence, 'checks': checks, 'incomplete': incomplete,
            'sections': report_sections(result, locale, states),
            'automatic_limit': details.get('auto_probe_coverage_limited') is True,
            'schema': mapping(result.get('analysis')).get('schema_version')}
