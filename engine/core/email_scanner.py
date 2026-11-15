"""Request-only email triage: reported authentication, local checks, optional DNS."""
import re
from email import policy
from email.parser import BytesParser
from html.parser import HTMLParser
from core.email_auth import aligned, domain, mailbox, parse_results
from core.email_dns import lookup_policy
from core.link_scanner import scan_link
from core.models import ThreatLevel, build_response

REPORTED = 'header_claim'
VERIFIED = 'local_analysis'


def authentication_assessment(header_status):
    header_explanations = {
        'present_untrusted': {
            'en': 'Authentication-Results values are claims in the uploaded file. Their receiving-server origin is not authenticated and the claims may have been edited.',
            'ar': 'قيم Authentication-Results ادعاءات داخل الملف المرفوع. لم نثبت صدورها عن الخادم المستقبِل وقد تكون عُدّلت.'},
        'absent': {
            'en': 'The uploaded file has no Authentication-Results header. This does not establish whether delivery-time SPF, DKIM, or DMARC checks existed.',
            'ar': 'لا تحتوي الرسالة المرفوعة على ترويسة Authentication-Results. لا يثبت ذلك وجود فحوص SPF أو DKIM أو DMARC وقت التسليم أو غيابها.'},
        'not_assessed': {
            'en': 'The message could not be parsed well enough to assess authentication headers.',
            'ar': 'تعذّر تحليل الرسالة بما يكفي لتقييم ترويسات المصادقة.'},
    }
    return {
        'header_claims': {'status': header_status, 'explanation': header_explanations[header_status]},
        'cryptographic_verification': {
            'status': 'not_performed',
            'explanation': {
                'en': 'Cryptographic DKIM signature verification and receiving-server authentication are not performed. Optional DNS checks inspect current SPF/DMARC policy only; they do not verify this message or its delivery-time results.',
                'ar': 'لا نجري تحققًا تشفيريًا من توقيع DKIM ولا نوثّق الخادم المستقبِل. تفحص استعلامات DNS الاختيارية سياسة SPF وDMARC الحالية فقط؛ ولا تتحقق من هذه الرسالة أو نتائج وقت تسليمها.'}},
    }

LINK_EXPLANATIONS_AR = {
    'Empty Input': 'الرابط المستخرج فارغ ولا يمكن تحليله.',
    'Invalid Website Address': 'تعذّر تحليل العنوان كرابط HTTP أو HTTPS؛ هذا خطأ إدخال وليس حكم تصيّد.',
    'HTTP Address: Connection Caution': 'يستخدم العنوان HTTP غير المشفّر؛ لم يُفحص الاتصال أو التحويل، ولا يثبت ذلك وحده التصيّد.',
    'IP-based URL': 'وجهة الرابط عنوان IP مباشر؛ هذا مؤشر بنيوي يستحق التحقق وليس دليلًا على الضرر.',
    'Shortened URL': 'يستخدم الرابط خدمة اختصار، ولم تُوسّع الوجهة المخفية.',
    'Suspicious TLD': 'طابق امتداد النطاق قائمة التحذير المحلية؛ لا يثبت الامتداد وحده وجود ضرر.',
    '@ Redirect Detected': 'يتضمن جزء الجهة في الرابط الرمز @ وقد يخفي الوجهة الفعلية؛ لم يُتبع أي تحويل.',
    'Excessive Subdomains': 'يحتوي اسم المضيف على أكثر من خمسة أجزاء؛ قد يصعب تمييز النطاق الفعلي.',
    'Encoded Characters': 'توجد فواصل روابط مرمّزة في جزء الجهة وقد تحجب الوجهة الفعلية.',
    'Possible Brand Impersonation': 'ظهر اسم علامة معروفة كنطاق فرعي؛ لا يثبت الاسم وحده الانتحال.',
    'Unusually Long URL': 'يتجاوز الرابط 200 محرف، وقد يصعب تدقيق الوجهة؛ لا يثبت الطول وجود ضرر.',
    'No Local Red Flags': 'لم تطابق بنية الرابط قواعد التحذير المحلية؛ لم تُختبر الوجهة أو السمعة عبر الإنترنت.',
}


class _Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.values = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() in ('a', 'area'):
            self.values.extend(value for key, value in attrs if key.lower() == 'href' and value)

    def handle_data(self, data):
        self.values.extend(re.findall(r'https?://[^\s<>"\']+', data, re.I))


def extract_links(message):
    seen, result = set(), []
    stack = [message]
    while stack:
        part = stack.pop()
        if part.get_content_disposition() == 'attachment' or part.get_filename():
            continue
        if part.is_multipart():
            stack.extend(reversed(list(part.iter_parts())))
            continue
        if part.get_content_type() not in ('text/plain', 'text/html'):
            continue
        try:
            text = part.get_content()
        except (LookupError, UnicodeError, ValueError):
            continue
        if not isinstance(text, str):
            continue
        if part.get_content_type() == 'text/html':
            reader = _Links()
            reader.feed(text)
            values = reader.values
        else:
            values = re.findall(r'https?://[^\s<>"\']+', text, re.I)
        for value in values:
            value = value.strip().rstrip('.,;!?)]}')
            if not re.match(r'^https?://', value, re.I) or value in seen:
                continue
            seen.add(value)
            if len(result) < 5:
                result.append(value)
    return result, len(seen)


def scan_email(eml_bytes: bytes, dns_consent: bool = False, resolver=None) -> dict:
    try:
        return _scan_email(eml_bytes, dns_consent, resolver)
    except (ValueError, TypeError, IndexError, UnicodeError, RecursionError, AttributeError):
        return _response([{'signal': 'unreadable_email', 'explanation': {
            'en': 'The email structure could not be interpreted; no authentication conclusion is available.',
            'ar': 'تعذّر تفسير بنية البريد؛ لا يتوفر استنتاج بشأن المصادقة.'},
            'source': 'Python email parser / local rules', 'basis': VERIFIED, 'severity': 'use_caution'}],
            {'analysis_status': 'inconclusive', 'email_metadata': {'analysis_status': 'inconclusive'},
             'authentication_assessment': authentication_assessment('not_assessed')})


def _scan_email(eml_bytes: bytes, dns_consent: bool = False, resolver=None) -> dict:
    evidence = []

    def add(signal, en, ar, severity='no_warning', basis=VERIFIED, source='Python email parser / local rules'):
        evidence.append({'signal': signal, 'explanation': {'en': en, 'ar': ar},
                         'source': source, 'basis': basis, 'severity': severity})

    try:
        if not eml_bytes or len(eml_bytes) > 5 * 1024 * 1024:
            raise ValueError()
        msg = BytesParser(policy=policy.default).parsebytes(eml_bytes)
    except (ValueError, TypeError, RecursionError):
        add('unreadable_email', 'The email could not be parsed; no authentication conclusion is available.',
            'تعذّر تحليل البريد؛ لا يتوفر استنتاج بشأن المصادقة.', 'use_caution')
        return _response(evidence, {'analysis_status': 'inconclusive', 'email_metadata': {'analysis_status': 'inconclusive'},
                                    'authentication_assessment': authentication_assessment('not_assessed')})

    sender = mailbox(msg.get('From', ''))
    reply = mailbox(msg.get('Reply-To', ''))
    path = mailbox(msg.get('Return-Path', ''))
    from_domain = sender['domain']
    from_headers = msg.get_all('From', [])
    addresses = getattr(msg.get('From'), 'addresses', ())
    valid_sender = len(from_headers) == 1 and len(addresses) == 1 and bool(from_domain)
    if not valid_sender:
        from_domain = None
        add('invalid_from', 'A single valid From mailbox is required; alignment cannot be established.',
            'يلزم عنوان مرسل واحد صالح؛ لا يمكن تحديد المحاذاة.', 'use_caution')
    if msg.defects or any(getattr(value, 'defects', ()) for _, value in msg.items()):
        add('malformed_headers', 'The parser found malformed message headers; interpretation is limited.',
            'اكتشف المحلّل ترويسات غير سليمة؛ تفسير النتائج محدود.', 'use_caution')

    auth = [parse_results(str(value), from_domain, str(msg.get('Return-Path', '')).strip() == '<>')
            for value in msg.get_all('Authentication-Results', [])]
    if not auth:
        add('authentication_unavailable', 'Authentication-Results is absent; this does not establish missing DNS policies or fraud.',
            'ترويسة نتائج المصادقة غير موجودة؛ لا يثبت ذلك غياب سياسات DNS أو وجود احتيال.', 'use_caution')
    else:
        add('reported_authentication', 'Authentication outcomes are claims in the uploaded receiving-server headers; their origin is not trusted or independently verified.',
            'نتائج المصادقة ادعاءات في ترويسات الخادم المستقبِل المرفوعة؛ لم يُوثق مصدرها أو يُتحقق منها بصورة مستقلة.',
            basis=REPORTED, source='Authentication-Results / RFC 8601')
        for index, row in enumerate(auth):
            if row['malformed']:
                add('malformed_authentication', 'An Authentication-Results field has unbalanced syntax and is inconclusive.',
                    'صياغة إحدى ترويسات نتائج المصادقة غير متوازنة ونتيجتها غير حاسمة.', 'use_caution')
            if any(m['method'] == 'dmarc' and m['result'] == 'fail' for m in row['methods']):
                add('reported_dmarc_failure', 'A receiving-server header reports DMARC failure; forwarding or configuration errors can also cause failure.',
                    'تبلّغ ترويسة الخادم عن فشل DMARC؛ قد تتسبب إعادة التوجيه أو أخطاء الإعداد أيضًا بالفشل.',
                    'use_caution', REPORTED, 'Authentication-Results / RFC 8601')
            if row['aligned_pass_relaxed'] is not True:
                add('no_reported_aligned_pass', 'No aligned SPF/DKIM pass could be established from this individual header; SPF pass alone is insufficient.',
                    'تعذّر إثبات نجاح SPF أو DKIM بمحاذاة صحيحة من هذه الترويسة منفردة؛ نجاح SPF وحده غير كافٍ.',
                    'use_caution', source='Local alignment calculation / RFC 7489')
            row['index'] = index + 1
        if len(auth) > 1:
            add('multiple_authentication_results', 'Multiple Authentication-Results fields are kept separate; no receiver is automatically trusted.',
                'تُعرض ترويسات نتائج المصادقة المتعددة منفصلة؛ لا تُمنح الثقة تلقائيًا لأي خادم.',
                source='Local header parsing / RFC 8601')

    spoofed = False
    if from_domain and sender['display_name']:
        embedded = re.findall(r'[a-z0-9.!#$%&\'*+/=?^_`{|}~-]+@(?:[a-z0-9-]+\.)+[a-z]{2,63}', sender['display_name'], re.I)
        claimed = [domain(value) for value in embedded]
        claimed.extend(domain(value) for value in re.findall(r'(?<![\w@])(?:[a-z0-9-]+\.)+[a-z]{2,63}\b', sender['display_name'], re.I))
        spoofed = any(value and aligned(value, from_domain) is False for value in claimed)
        if spoofed:
            add('display_name_spoofing', 'The display name contains a mailbox from a different organizational domain; verify the sender independently.',
                'يتضمن اسم العرض عنوان بريد يتبع نطاقًا مؤسسيًا مختلفًا؛ تحقّق من المرسل بصورة مستقلة.', 'use_caution')
    if from_domain and reply['domain'] and aligned(reply['domain'], from_domain) is False:
        add('reply_to_mismatch', 'Reply-To uses a different organizational domain; this can be legitimate but deserves review.',
            'يستخدم عنوان الرد نطاقًا مؤسسيًا مختلفًا؛ قد يكون مشروعًا لكنه يستحق المراجعة.', 'use_caution')
    signatures = []
    for value in msg.get_all('DKIM-Signature', []):
        match = re.search(r'(?:^|;)\s*d\s*=\s*([^;\s]+)', str(value), re.I)
        if match and domain(match.group(1)):
            signatures.append(domain(match.group(1)))
    if signatures:
        add('dkim_signature_present', 'DKIM signing domains were extracted; signatures were not cryptographically verified.',
            'استُخرجت نطاقات توقيع DKIM؛ لم تُتحقق التوقيعات تشفيريًا.')
    dns = lookup_policy(from_domain, resolver) if dns_consent is True and from_domain else {
        'basis': VERIFIED, 'spf': {'status': 'not_requested'}, 'dmarc': {'status': 'not_requested'}}
    if dns_consent is True and from_domain:
        add('dns_policy_lookup', 'Current SPF/DMARC DNS presence and policy were queried; this does not authenticate this message or its delivery-time policy.',
            'استُعلم عن وجود سجلات SPF وDMARC الحالية وسياساتها؛ لا يصادق ذلك على الرسالة أو سياسة وقت تسليمها.',
            'use_caution' if any(dns[k]['status'] in ('unavailable', 'invalid') for k in ('spf', 'dmarc')) else 'no_warning',
            source='Live DNS TXT / dnspython')
    policy_info = dns['dmarc']
    for row in auth:
        methods = [m for m in row['methods'] if m['method'] in ('spf', 'dkim')]
        matches = []
        for method in methods:
            mode = 'strict' if policy_info.get('aspf' if method['method'] == 'spf' else 'adkim') == 's' else 'relaxed'
            matches.append(method['result'] == 'pass' and method['alignment'][mode] is True)
        row['policy_aligned_pass'] = (any(matches) if methods and not row['malformed'] else None)
        row['alignment_policy_source'] = 'live_dns' if policy_info.get('status') == 'present' else 'assumed_relaxed_show_both_modes'
        if policy_info.get('status') == 'present' and not row['policy_aligned_pass']:
            add('policy_alignment_not_established', 'The reported mechanisms do not establish alignment under the currently retrieved DMARC policy.',
                'لا تثبت آليات المصادقة المبلّغ عنها المحاذاة وفق سياسة DMARC الحالية.', 'use_caution')

    links, links_found = extract_links(msg)
    analyzed = []
    for index, url in enumerate(links, 1):
        checked = scan_link(url)
        analyzed.append({'index': index, 'url': url, 'threat_level': checked['threat_level'],
                         'checks': checked['indicators'], 'basis': VERIFIED})
        add('link_' + str(index), 'An extracted link was analyzed with the local URL rules; its destination and reputation were not checked online.',
            'حُلّل رابط مستخرج بقواعد الروابط المحلية؛ لم تُفحص وجهته أو سمعته عبر الإنترنت.',
            source='Local link scanner')
        for rule_index, check in enumerate(checked['indicators'], 1):
            key = 'Suspicious TLD' if check['label'].startswith('Suspicious TLD') else check['label']
            add(f'link_{index}_rule_{rule_index}', check['detail'], check.get('explanation', {}).get('ar') or LINK_EXPLANATIONS_AR.get(key,
                'طابق الرابط قاعدة محلية؛ راجع بيانات التحليل ولا تفترض أن النتيجة تضمن الأمان.'),
                check['severity'], source='Local link scanner / ' + check['label'])
    if spoofed and any(m['method'] == 'dmarc' and m['result'] == 'fail' for row in auth for m in row['methods']):
        add('combined_spoofing_signals', 'A display-name mailbox mismatch coincides with reported DMARC failure; treat this as a potential threat, not proof.',
            'تزامن اختلاف عنوان اسم العرض مع فشل DMARC مبلّغ عنه؛ تعامل معه كتهديد محتمل، وليس دليلًا قاطعًا.', 'potential_threat')
    add('analysis_limits', 'These are rule-based checks, not a trained classifier; headers, sender identity and attachments are not independently authenticated.',
        'هذه فحوص قائمة على قواعد وليست مصنّفًا مدرّبًا؛ لم تُوثق الترويسات أو هوية المرسل أو المرفقات بصورة مستقلة.')
    status = 'ok' if valid_sender and auth and all(row['methods'] and not row['malformed']
        and row['aligned_pass_relaxed'] is not None for row in auth) else 'inconclusive'
    if dns_consent is True and any(dns[k]['status'] in ('unavailable', 'invalid') for k in ('spf', 'dmarc')):
        status = 'inconclusive'
    assessment = authentication_assessment('present_untrusted' if auth else 'absent')
    metadata = {'analysis_status': status, 'authentication_results_count': len(auth),
                'received_count': len(msg.get_all('Received', [])), 'links_analyzed': len(analyzed),
                'links_found': links_found, 'dns_requested': dns_consent is True,
                'header_claims_status': assessment['header_claims']['status'],
                'cryptographic_verification_status': assessment['cryptographic_verification']['status'],
                'spf_dns_status': dns['spf']['status'], 'dmarc_dns_status': dns['dmarc']['status']}
    details = {'analysis_status': status, 'email_metadata': metadata, 'sender': sender, 'reply_to_mailbox': reply,
               'return_path_mailbox': path, 'message_id': str(msg.get('Message-ID', '')),
               'received_chain': [str(value) for value in msg.get_all('Received', [])],
               'authentication_results': auth, 'authentication_results_raw': [str(v) for v in msg.get_all('Authentication-Results', [])],
               'dkim_signing_domains': signatures, 'dns': dns, 'links': analyzed,
               'external_apis_used': ['dns_txt'] if dns_consent is True and from_domain else [],
               'trust_boundary': 'unverified_uploaded_headers', 'authentication_assessment': assessment}
    return _response(evidence, details)


def _response(evidence, details):
    levels = {row['severity'] for row in evidence}
    level = 'potential_threat' if 'potential_threat' in levels else 'use_caution' if 'use_caution' in levels else 'no_warning'
    summaries = {
        'potential_threat': ('Potential threat signals were found; verify the sender independently before opening links or responding.',
                             'ظهرت مؤشرات تهديد محتمل؛ تحقّق من المرسل بصورة مستقلة قبل فتح الروابط أو الرد.'),
        'use_caution': ('Some email checks are inconclusive or raise caution; verify the sender independently before responding.',
                        'بعض فحوص البريد غير حاسمة أو تستدعي الحذر؛ تحقّق من المرسل بصورة مستقلة قبل الرد.'),
        'no_warning': ('No warning matched these limited checks; reported authentication does not guarantee sender identity or safety.',
                       'لم تظهر تحذيرات في هذه الفحوص المحدودة؛ لا تضمن المصادقة المبلّغ عنها هوية المرسل أو الأمان.')}
    en, ar = summaries[level]
    result = build_response('email', ThreatLevel(level), en, details=details)
    result.update(summary_ar=ar, evidence=evidence, lookup_status=details['analysis_status'])
    result['indicators'] = [{'label': row['signal'], 'detail': row['explanation']['en'],
                             'severity': row['severity'], 'source': row['source'],
                             'basis': row['basis'], 'explanation': row['explanation']} for row in evidence]
    return result

