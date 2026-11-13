"""Typed QR inspection. Never follow a URI or disclose credential fields."""
import re
from urllib.parse import urlsplit, parse_qsl, unquote
from core.link_scanner import scan_link
from core.models import build_response, ThreatLevel


def analyze_qr_payload(payload: str, total: int = 1) -> dict:
    if not payload or len(payload) > 8192:
        raise ValueError('QR payload must contain 1–8192 characters.')
    evidence = []
    details = {'qr_type': 'TEXT', 'total_codes_found': total, 'analysis_status': 'ok',
               'full_url': None, 'external_apis_used': [], 'actions_performed': False}
    def add(signal, en, ar, severity='use_caution'):
        evidence.append({'signal': signal, 'label': en, 'label_ar': ar,
            'explanation': {'en': en, 'ar': ar}, 'source': 'Local typed QR inspection', 'severity': severity})
    value = payload.strip()
    lower = value.lower()
    if value.upper().startswith('WIFI:'):
        pairs = re.findall(r'(?:^|;)([A-Za-z]+):((?:\\.|[^;])*)', value[5:])
        values = {key.upper(): re.sub(r'\\(.)', r'\1', item) for key, item in pairs}
        encryption = values.get('T', 'nopass').upper()
        password = values.get('P', '')
        details.update(qr_type='WIFI', ssid=values.get('S', ''), encryption=encryption,
            password_present=bool(password), hidden_network=values.get('H', '').lower() == 'true',
            extracted_data='[Wi-Fi credentials omitted]')
        if not values.get('S'):
            details['analysis_status'] = 'inconclusive'
            add('wifi_incomplete', 'Wi-Fi network name is missing; no connection was attempted.', 'اسم شبكة Wi-Fi مفقود؛ لم تُحاول أي وصلة.')
        elif encryption in ('NOPASS', 'NONE', ''):
            add('wifi_open', 'Open Wi-Fi is advertised; the access point and owner were not verified.', 'تُعلن شبكة Wi-Fi مفتوحة؛ لم تُتحقق نقطة الوصول أو مالكها.')
        elif encryption == 'WEP':
            add('wifi_wep', 'Obsolete WEP encryption is advertised; no network was joined.', 'يُعلن تشفير WEP قديم؛ لم يُتصل بالشبكة.')
        elif encryption not in ('WPA', 'WPA2', 'WPA3', 'SAE', 'WPA2-EAP'):
            details['analysis_status'] = 'inconclusive'
            add('wifi_unknown', 'Wi-Fi security could not be interpreted.', 'تعذّر تفسير إعداد أمان Wi-Fi.')
        elif not password and encryption != 'WPA2-EAP':
            details['analysis_status'] = 'inconclusive'
            add('wifi_missing_password', 'A protected network is declared without a password.', 'أُعلنت شبكة محمية دون كلمة مرور.')
        else:
            add('wifi_declared', 'Protected Wi-Fi is advertised; its actual security and owner were not verified.', 'أُعلن Wi-Fi محمي؛ لم يُتحقق من أمانه الفعلي أو مالكه.', 'no_warning')
    elif lower.startswith('otpauth:'):
        details.update(qr_type='AUTHENTICATOR', extracted_data='[Authenticator secret omitted]')
        add('authenticator', 'Authenticator setup secrets are hidden; nothing was imported.', 'أُخفيت أسرار إعداد المصادقة؛ لم يُستورد شيء.')
    elif lower.startswith(('http://', 'https://', 'www.')) or re.match(r'^(?:[a-z0-9-]+\.)+[a-z]{2,63}(?:[/:?#]|$)', value, re.I):
        checked = scan_link(value)
        data = checked['details']
        details.update(qr_type='URL', host=data.get('host', ''), registered_domain=data.get('registered_domain', ''),
                       reputation_allowed=bool(data.get('input_valid')), lexical_score=data.get('lexical_score'))
        # Credential-bearing URLs cannot safely be previewed or sent to providers.
        sensitive = False
        try:
            parsed = urlsplit(value if '://' in value else 'https://' + value)
            sensitive = bool(parsed.username or parsed.password) or any(key.casefold() in
                {'password', 'passwd', 'secret', 'token', 'access_token', 'api_key', 'apikey', 'otp', 'authorization'}
                for key, _ in parse_qsl(parsed.query + '&' + parsed.fragment, keep_blank_values=True))
        except ValueError:
            sensitive = True
        if sensitive:
            details.update(extracted_data='[Credential-bearing URL omitted]', credential_redacted=True, reputation_allowed=False)
            add('url_credentials', 'This URL contains credential fields; a full safe preview is unavailable and external actions are disabled.', 'يتضمن الرابط حقول اعتماد؛ تعذّرت معاينة كاملة آمنة وعُطلت الإجراءات الخارجية.')
        else:
            details.update(full_url=value, extracted_data=value)
        for indicator in checked['indicators']:
            explanation = indicator.get('explanation', {'en': indicator['detail'], 'ar': 'مؤشر من فحص الروابط المحلي؛ لا يثبت الضرر أو الأمان.'})
            evidence.append({'signal': indicator.get('id', 'url_rule'), 'label': indicator['label'],
                'label_ar': indicator.get('label_ar', 'فحص رابط محلي'), 'explanation': explanation,
                'source': 'Offline link scanner', 'severity': indicator['severity']})
        if not data.get('input_valid'):
            details['analysis_status'] = 'inconclusive'
    elif lower.startswith('begin:vcard'):
        lines = re.sub(r'\r?\n[ \t]', '', value).replace('\r\n', '\n').split('\n')
        contact = {}
        contact_urls = []
        for line in lines:
            key, sep, item = line.partition(':')
            field = key.split(';', 1)[0].upper()
            if sep and field in ('FN', 'ORG', 'TEL', 'EMAIL'):
                contact.setdefault(field, []).append(item[:500])
            if sep and field == 'URL' and item.lower().startswith(('http://', 'https://')) and len(contact_urls) < 5:
                inspected = analyze_qr_payload(item)
                contact_urls.append(inspected['details'])
                evidence.extend(inspected['evidence'])
        details.update(qr_type='VCARD', contact={key: items[:10] for key, items in contact.items()},
                       contact_urls=contact_urls,
                       extracted_data='[Structured contact fields; private/raw vCard fields omitted]')
        if not value.upper().endswith('END:VCARD'):
            details['analysis_status'] = 'inconclusive'
        add('contact', 'Contact fields were parsed, not imported or verified; private vCard keys are omitted.', 'حُلّلت حقول الاتصال دون استيرادها أو التحقق منها؛ أُخفيت حقول المفاتيح الخاصة.')
    elif lower.startswith(('sms:', 'smsto:', 'mmsto:')):
        if lower.startswith(('smsto:', 'mmsto:')):
            parts = value.split(':', 2)
            recipient = parts[1]
            body_length = len(parts[2]) if len(parts) > 2 else 0
        else:
            try:
                parsed = urlsplit(value)
                recipient = unquote(parsed.path)
                body_length = sum(len(item) for key, item in parse_qsl(parsed.query) if key.lower() == 'body')
            except ValueError:
                recipient, body_length = '', 0
                details['analysis_status'] = 'inconclusive'
        if not re.fullmatch(r'[+0-9()., -]{1,160}', recipient):
            recipient = ''
            details['analysis_status'] = 'inconclusive'
        details.update(qr_type='SMS', recipient=recipient, body_length=body_length,
                       extracted_data='[SMS body omitted]')
        add('sms', 'This URI can compose a message; no SMS was composed or sent and its body is hidden.', 'قد ينشئ هذا URI رسالة؛ لم تُنشأ أو تُرسل SMS وأُخفي محتواها.')
    elif lower.startswith('tel:'):
        phone = unquote(value[4:]).split(';', 1)[0].split('?', 1)[0]
        if not re.fullmatch(r'[+0-9(). -]{1,160}', phone):
            phone = ''
            details['analysis_status'] = 'inconclusive'
        details.update(qr_type='TEL', phone=phone, extracted_data='[Telephone URI parsed; no call made]')
        add('tel', 'This is a telephone URI; ownership and call charges were not verified and no call was made.', 'هذا URI هاتفي؛ لم تُتحقق الملكية أو رسوم المكالمة ولم يُجرَ اتصال.')
    elif lower.startswith(('bitcoin:', 'ethereum:', 'lightning:', 'upi:', 'payto:', 'iban:')):
        details.update(qr_type='PAYMENT', payment_scheme=lower.split(':', 1)[0],
                       extracted_data='[Payment URI identified; raw recipient/authorization data omitted]')
        add('payment', 'A payment URI was identified; payee, amount and authenticity were not verified and no payment was initiated.', 'تعرّف الفحص إلى URI دفع؛ لم تُتحقق الجهة أو المبلغ أو الأصالة ولم يُبدأ دفع.')
    elif lower.startswith(('javascript:', 'data:')):
        checked = scan_link(value)
        details.update(qr_type='DANGEROUS_URI', extracted_data='[Executable/embedded URI content omitted]')
        add('active_uri', 'An executable or embedded URI scheme was found; it was not executed.', 'وُجد مخطط URI تنفيذي أو مضمّن؛ لم يُنفّذ.', checked['threat_level'])
    else:
        details.update(qr_type='TEXT', extracted_data='[Unstructured QR text omitted]', text_length=len(payload))
        add('text', 'Unstructured QR text was detected; no application or destination was opened.', 'وُجد نص QR غير منظّم؛ لم يُفتح تطبيق أو وجهة.', 'no_warning')
    if total > 1:
        add('multiple_codes', 'Multiple unique payloads were decoded; review every displayed result before acting.', 'فُكّت محتويات فريدة متعددة؛ راجع كل نتيجة معروضة قبل التصرف.', 'no_warning')
    return qr_response(evidence, details)


def qr_response(evidence, details):
    levels = {item['severity'] for item in evidence}
    level = 'potential_threat' if 'potential_threat' in levels else 'use_caution' if 'use_caution' in levels else 'no_warning'
    en = 'QR contents were inspected locally; no link was visited, network joined, contact imported, call made or payment sent.'
    ar = 'فُحص محتوى QR محليًا؛ لم تُزر روابط أو يُتصل بشبكة أو يُستورد اتصال أو تُجرَ مكالمة أو يُرسل دفع.'
    if details.get('analysis_status') == 'inconclusive':
        en, ar = 'QR inspection is inconclusive or partial; no safety conclusion is available.', 'فحص QR غير حاسم أو جزئي؛ لا يتوفر استنتاج بشأن الأمان.'
    result = build_response('qr', ThreatLevel(level), en, details=details)
    result.update(summary_ar=ar, evidence=evidence)
    result['indicators'] = [{**item, 'detail': item['explanation']['en']} for item in evidence]
    return result

