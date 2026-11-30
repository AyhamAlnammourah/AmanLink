"""Citizen-friendly Simple Mode presentation built from authentic scanner results."""

STATE_META = {
    'no_warning': {
        'color': '#A3E635',
        'rgb': '163, 230, 53',
        'icon': 'shield_check',
        'tone': 'no_warning',
        'title': {'ar': 'لم نرصد مؤشرات خطر', 'en': 'No warning signs detected'},
        'description': {
            'ar': 'لم تكشف الفحوص المكتملة عن مؤشرات تهديد مؤكدة.',
            'en': 'Completed checks did not detect confirmed threat indicators.',
        },
        'final_title': {'ar': 'القرار النهائي: لا تحذيرات مرصودة', 'en': 'Final decision: No warnings detected'},
        'final_text': {
            'ar': 'لا توجد تحذيرات معروفة ضمن الفحوص المكتملة.',
            'en': 'There are no known warnings from the completed checks.',
        },
    },
    'use_caution': {
        'color': '#F59E0B',
        'rgb': '245, 158, 11',
        'icon': 'shield_alert',
        'tone': 'use_caution',
        'title': {'ar': 'انتبه! هذا المحتوى مشبوه', 'en': 'Caution! This content looks suspicious'},
        'description': {
            'ar': 'رصدنا مؤشرات تستدعي الحذر والتحقق قبل المتابعة.',
            'en': 'We detected indicators that call for caution and verification before proceeding.',
        },
        'final_title': {'ar': 'القرار النهائي: تعامل بحذر', 'en': 'Final decision: Proceed with caution'},
        'final_text': {
            'ar': 'ننصحك بعدم المتابعة حتى تتحقق من المصدر.',
            'en': 'We recommend not proceeding until you verify the source.',
        },
    },
    'potential_threat': {
        'color': '#EF4444',
        'rgb': '239, 68, 68',
        'icon': 'shield_x',
        'tone': 'potential_threat',
        'title': {'ar': 'تحذير! تم رصد خطر', 'en': 'Warning! A threat was detected'},
        'description': {
            'ar': 'رصدنا مؤشرات قوية على أن هذا المحتوى قد يكون ضاراً أو احتيالياً.',
            'en': 'We detected strong indicators that this content may be harmful or fraudulent.',
        },
        'final_title': {'ar': 'القرار النهائي: خطر محتمل', 'en': 'Final decision: Potential threat'},
        'final_text': {
            'ar': 'ننصحك بتجنب هذا المحتوى.',
            'en': 'We recommend avoiding this content.',
        },
    },
    'critical': {
        'color': '#DC2626',
        'rgb': '220, 38, 38',
        'icon': 'octagon_alert',
        'tone': 'potential_threat',
        'title': {'ar': 'خطر حرج! لا تتابع', 'en': 'Critical danger! Do not proceed'},
        'description': {
            'ar': 'تشير نتائج الفحص إلى وجود تهديد بالغ الخطورة.',
            'en': 'Scan findings indicate a severe threat.',
        },
        'final_title': {'ar': 'القرار النهائي: خطر حرج', 'en': 'Final decision: Critical danger'},
        'final_text': {
            'ar': 'تجنب هذا المحتوى واتخذ إجراءات الحماية اللازمة.',
            'en': 'Avoid this content and take appropriate protective actions.',
        },
    },
    'inconclusive': {
        'color': '#94A3B8',
        'rgb': '148, 163, 184',
        'icon': 'shield_question',
        'tone': 'inconclusive',
        'title': {'ar': 'لم نتمكن من التأكد', 'en': 'Could not verify safety'},
        'description': {
            'ar': 'البيانات المتوفرة غير كافية لتحديد مدى خطورة هذا المحتوى.',
            'en': 'Available data is insufficient to determine the risk of this content.',
        },
        'final_title': {'ar': 'القرار النهائي: النتيجة غير حاسمة', 'en': 'Final decision: Inconclusive'},
        'final_text': {
            'ar': 'لا يمكن تأكيد سلامة المحتوى حالياً.',
            'en': 'The safety of this content cannot be confirmed right now.',
        },
    },
    'pending': {
        'color': '#94A3B8',
        'rgb': '148, 163, 184',
        'icon': 'pending',
        'tone': 'inconclusive',
        'title': {'ar': 'جارٍ فحص المحتوى...', 'en': 'Scanning content...'},
        'description': {
            'ar': 'الفحص قيد المعالجة حالياً. ستظهر النتيجة النهائية فور اكتمال التحقق.',
            'en': 'The scan is currently in progress. The final result will appear once verification finishes.',
        },
        'final_title': {'ar': 'الحالة: قيد المعالجة', 'en': 'Status: In progress'},
        'final_text': {
            'ar': 'لا تتفاعل مع المحتوى قبل اكتمال الفحص وظهور النتيجة.',
            'en': 'Do not interact with the content until the scan finishes and a result appears.',
        },
    },
}

UI_COPY = {
    'ar': {
        'recommendations_title': 'توصياتنا لك',
        'reasons_title': 'لماذا ظهر هذا التنبيه؟',
        'scan_another': 'فحص آخر',
        'view_expert': 'معلومات الخبير',
        'copy': 'نسخ',
        'copied': 'تم النسخ',
        'privacy_note': 'لا تُحفظ محتويات الفحص. الفحص إرشادي وليس ضماناً مطلقاً للأمان.',
        'item_labels': {
            'link': 'الرابط الذي تم فحصه',
            'domain': 'النطاق الذي تم فحصه',
            'ip': 'العنوان الذي تم فحصه',
            'file': 'الملف الذي تم فحصه',
            'message': 'الرسالة التي تم فحصها',
            'qr': 'رمز QR الذي تم فحصه',
            'email': 'البريد الإلكتروني الذي تم فحصه',
            'breach': 'الحساب الذي تم فحصه',
        },
    },
    'en': {
        'recommendations_title': 'Our recommendations for you',
        'reasons_title': 'Why should you be cautious?',
        'scan_another': 'Scan another',
        'view_expert': 'Expert information',
        'copy': 'Copy',
        'copied': 'Copied',
        'privacy_note': 'Scan inputs are not saved. Results provide guidance, not a guarantee of safety.',
        'item_labels': {
            'link': 'Scanned link',
            'domain': 'Scanned domain',
            'ip': 'Scanned address',
            'file': 'Scanned file',
            'message': 'Scanned message',
            'qr': 'Scanned QR code',
            'email': 'Scanned email',
            'breach': 'Checked account',
        },
    },
}

# Plain-language explanations mapped from engine signal IDs without exposing technical telemetry.
HUMAN_REASONS = {
    'http': ('The link does not use an encrypted connection.', 'الرابط يستخدم اتصالاً غير محمي.'),
    'shortener': ('This is a shortened link that hides the real destination.', 'هذا رابط مختصر يخفي الوجهة الحقيقية للموقع.'),
    'userinfo': ('The link is formatted in a way that can disguise the real site.', 'صياغة الرابط قد تخفي اسم الموقع الحقيقي.'),
    'ip_host': ('The link points directly to a numeric address instead of a site name.', 'الرابط يشير مباشرة إلى رقم عنوان بدلاً من اسم موقع معروف.'),
    'dangerous_scheme': ('The link uses an executable format rather than a standard website address.', 'الرابط يستخدم صيغة قابلة للتنفيذ وليست عنوان موقع عادي.'),
    'encoded_authority': ('Part of the site address uses hidden encoding.', 'جزء من عنوان الموقع يحتوي على رموز تخفي شكله الطبيعي.'),
    'idn_homoglyph': ('The site name visually resembles a known official service.', 'اسم الموقع يشابه بصرياً اسم جهة معروفة.'),
    'typosquatting': ('The site name looks like a misspelling of a known service.', 'اسم الموقع قريب جداً من اسم جهة معروفة وقد يكون مقلداً.'),
    'brand_subdomain': ('A known brand name appears in an unexpected part of the address.', 'ظهر اسم جهة معروفة في موضع غير معتاد داخل العنوان.'),
    'brand_path': ('A known brand name appears in the address path of an unrelated site.', 'ظهر اسم جهة معروفة ضمن مسار موقع غير تابع لها.'),
    'suspicious_tld': ('The site ending is commonly seen in unverified links.', 'لاحقة الموقع تستدعي التحقق من هوية الجهة.'),
    'deep_subdomains': ('The web address is unusually long and layered.', 'عنوان الموقع متشعب على نحو غير معتاد.'),
    'many_hyphens': ('The site name contains unusually many dashes.', 'اسم الموقع يحتوي على شرطات كثيرة غير معتادة.'),
    'many_digits': ('The site name contains many numbers.', 'اسم الموقع يحتوي على أرقام كثيرة غير معتادة.'),
    'long_url': ('The web address is unusually long.', 'الرابط طويل على نحو يستدعي الانتباه.'),
    'sensitive_keywords': ('The address uses words related to accounts or login pages.', 'يحتوي العنوان على كلمات تتعلق بالحسابات أو تسجيل الدخول.'),
    'odd_port': ('The link targets an unusual service address.', 'يستخدم الرابط مدخل خدمة غير معتاد.'),
    'redirect_parameter_name': ('The link includes a parameter that can forward you elsewhere.', 'يتضمن الرابط توجيهاً قد ينقلك إلى صفحة أخرى.'),
    'sensitive_parameter_name': ('The link references sensitive account fields.', 'يشير الرابط إلى حقول متعلقة ببيانات حساسة.'),
    'tls_verification_failed': ('The site security check failed during verification.', 'تعذر التحقق من موثوقية اتصال الموقع.'),
    'url_reputation_potential_threat': ('Security services flagged this link as potentially harmful.', 'أبلغت فحوص الأمان عن مؤشر خطر مرتبط بهذا الرابط.'),
    'url_reputation_use_caution': ('Security services reported a suspicious indicator for this link.', 'أبلغت فحوص الأمان عن مؤشر يستدعي الحذر لهذا الرابط.'),
    'identity': ('The content claims to come from an official or trusted party.', 'يدّعي المحتوى الانتماء إلى جهة رسمية أو موثوقة.'),
    'pressure': ('The message uses urgency to push you into acting quickly.', 'تتضمن الرسالة أسلوب استعجال أو ضغط لاتخاذ قرار سريع.'),
    'action': ('The content asks you to click, open, or complete an action immediately.', 'يطلب المحتوى تنفيذ إجراء فوري.'),
    'sensitive_request': ('The content asks for a password, verification code, or card details.', 'يطلب المحتوى كلمة مرور أو رمز تحقق أو بيانات مالية.'),
    'destination': ('The content points to an unverified destination.', 'يوجه المحتوى إلى وجهة غير موثوقة.'),
    'extension_mismatch': ('The file type does not match its filename.', 'نوع الملف الحقيقي لا يطابق اسمه الظاهر.'),
    'double_extension': ('The filename appears disguised to look like a harmless document.', 'اسم الملف مموّه ليبدو كمستند عادي.'),
    'mime_mismatch': ('The file content differs from what its description claims.', 'محتوى الملف الفعلي يختلف عن وصفه الظاهر.'),
    'hibp_found': ('This account appeared in known data breach records.', 'ظهر هذا البريد الإلكتروني في سجلات تسريبات بيانات معروفة.'),
    'hibp_inconclusive': ('The breach lookup could not be completed.', 'تعذّر إكمال التحقق من سجلات التسريبات.'),
    'newly_registered_30d': ('This site name was registered very recently.', 'تم تسجيل اسم هذا الموقع حديثاً جداً.'),
    'newly_registered_90d': ('This site name was registered recently.', 'تم تسجيل اسم هذا الموقع خلال فترة قريبة.'),
    'ip_address_scope': ('This is a direct network address; no site safety rating is available alone.', 'هذا عنوان رقمي مباشر ولا يكفي وحده للحكم على الأمان.'),
}

CRITICAL_SIGNALS = frozenset({
    'dangerous_scheme',
    'url_reputation_potential_threat',
    'sensitive_request',
    'double_extension',
    'malware_signature',
    'virustotal_malicious',
    'safe_browsing_match',
})


def _recommendations_for(scan_kind, state, locale):
    idx = 1 if locale == 'ar' else 0
    if state == 'pending':
        pending_recs = [
            ('Wait a few seconds for the check to complete.', 'انتظر بضع ثوانٍ حتى يكتمل الفحص.'),
            ('Do not open the content or share personal details in the meantime.', 'لا تفتح المحتوى ولا تشارك أي بيانات شخصية أثناء الانتظار.'),
        ]
        return [row[idx] for row in pending_recs]

    if scan_kind == 'breach':
        breach_recs = {
            'no_warning': [
                ('Keep using a unique, strong password for this account.', 'حافظ على استخدام كلمة مرور قوية وفريدة لهذا الحساب.'),
                ('Enable two-factor authentication for extra protection.', 'فعّل التحقق بخطوتين لحماية إضافية.'),
            ],
            'use_caution': [
                ('Check your account activity for any unfamiliar sign-ins.', 'تحقق من نشاط حسابك للتأكد من عدم وجود تسجيلات دخول غريبة.'),
                ('Enable two-factor authentication if it is not already on.', 'فعّل التحقق بخطوتين إذا لم يكن مفعّلاً.'),
                ('Retry the breach check later if the lookup could not finish.', 'أعد فحص التسريبات لاحقاً إذا لم يكتمل الاستعلام.'),
            ],
            'potential_threat': [
                ('Change your account password immediately.', 'غيّر كلمة مرور هذا الحساب فوراً.'),
                ('Change the password on any other service where you reused it.', 'غيّر كلمة المرور في أي موقع آخر استخدمت فيه الكلمة نفسها.'),
                ('Enable two-factor authentication right away.', 'فعّل التحقق بخطوتين فوراً.'),
            ],
            'critical': [
                ('Stop using the exposed password immediately and change it.', 'أوقف استخدام كلمة المرور المسربة فوراً وقم بتغييرها.'),
                ('Enable two-factor authentication and review recent account activity.', 'فعّل التحقق بخطوتين وراجع آخر عمليات الدخول إلى حسابك.'),
                ('Watch out for follow-up phishing messages targeting this email.', 'احذر من أي رسائل احتيالية لاحقة تستهدف هذا البريد.'),
            ],
            'inconclusive': [
                ('Treat the account cautiously and verify security settings directly.', 'تعامل مع الحساب بحذر وراجع إعدادات الأمان مباشرة من الموقع الرسمي.'),
                ('Retry the breach check shortly.', 'أعد الفحص إذا كانت الخدمة غير متاحة مؤقتاً.'),
            ],
        }
        return [row[idx] for row in breach_recs.get(state, breach_recs['inconclusive'])]

    if scan_kind == 'file':
        file_recs = {
            'no_warning': [
                ('Only open files from senders you know and expected.', 'افتح الملفات فقط إذا كانت من مرسل تعرفه وتنتظرها منه.'),
                ('Avoid enabling macros or extra permissions unless you trust the source.', 'تجنب تفعيل وحدات الماكرو أو الأذونات الإضافية دون التأكد من المصدر.'),
            ],
            'use_caution': [
                ('Do not open or run the file before confirming it with the sender.', 'لا تفتح الملف أو تشغّله قبل التأكد من المرسل عبر وسيلة أخرى.'),
                ('Do not share personal or work details requested by the file.', 'لا تشارك أي بيانات شخصية أو بنكية إذا طلبها الملف.'),
            ],
            'potential_threat': [
                ('Do not open or run this file.', 'لا تفتح هذا الملف ولا تشغّله.'),
                ('Delete the file from your device if you no longer need to keep it safely isolated.', 'احذف الملف أو أبقِه معزولاً وتجنب تشغيله.'),
                ('Do not forward or share this file with others.', 'لا تشارك هذا الملف مع الآخرين.'),
            ],
            'critical': [
                ('Stop interacting with this file immediately and do not run it.', 'أوقف التفاعل مع الملف فوراً ولا تقم بتشغيله.'),
                ('Do not download related files from the same sender or link.', 'لا تحمّل أي ملفات أخرى مرتبطة بالمرسل نفسه.'),
                ('If you already opened it, disconnect and run a device security check.', 'إذا كنت قد فتحته بالفعل، اتخذ إجراءات الحماية المناسبة لفحص جهازك.'),
            ],
            'inconclusive': [
                ('Handle the file carefully and confirm who sent it.', 'تعامل مع الملف بحذر وتأكد من هوية المرسل.'),
                ('Avoid opening it on a device holding sensitive information.', 'تجنب فتحه على جهاز يحتوي على معلومات حساسة.'),
                ('Retry the check if a service was temporarily unavailable.', 'أعد الفحص إذا كانت الخدمة غير متاحة مؤقتاً.'),
            ],
        }
        return [row[idx] for row in file_recs.get(state, file_recs['inconclusive'])]

    if scan_kind in {'message', 'email'}:
        msg_recs = {
            'no_warning': [
                ('Confirm the sender through an official channel before sending money or data.', 'تحقق من هوية المرسل عبر قناة رسمية قبل إرسال أموال أو معلومات.'),
                ('Never share one-time verification codes or passwords with anyone.', 'لا تشارك رموز التحقق أو كلمات المرور مع أي شخص.'),
            ],
            'use_caution': [
                ('Do not share passwords or verification codes.', 'لا تدخل كلمات المرور ولا تشارك رموز التحقق.'),
                ('Do not reply with personal or banking information.', 'لا تشارك معلوماتك الشخصية أو البنكية.'),
                ('Contact the organization through its official number or site to verify.', 'تحقق من المصدر عبر الموقع أو الرقم الرسمي قبل المتابعة.'),
            ],
            'potential_threat': [
                ('Do not reply to the sender or click any links inside.', 'لا ترد على المرسل ولا تفتح أي روابط أو مرفقات داخل الرسالة.'),
                ('Do not share personal, account, or banking information.', 'لا تدخل بياناتك الشخصية أو البنكية.'),
                ('Do not forward this message to others.', 'لا تشارك المحتوى مع الآخرين.'),
            ],
            'critical': [
                ('Stop interacting with this message immediately.', 'أوقف التفاعل مع المحتوى فوراً.'),
                ('Do not download attachments or follow any links inside it.', 'لا تحمّل أي ملفات مرتبطة به.'),
                ('If you already shared a code or password, change your password and contact your bank.', 'إذا أدخلت بيانات حساسة بالفعل، اتخذ إجراءات الحماية المناسبة فوراً.'),
            ],
            'inconclusive': [
                ('Read the message carefully and do not rush into any request.', 'تعامل مع المحتوى بحذر ولا تتعجل في تنفيذ أي طلب.'),
                ('Verify the sender independently before responding.', 'تحقق من المصدر بشكل مستقل.'),
                ('Retry the scan if external verification was unavailable.', 'أعد الفحص إذا كانت الخدمة غير متاحة مؤقتاً.'),
            ],
        }
        return [row[idx] for row in msg_recs.get(state, msg_recs['inconclusive'])]

    # Default guidance for links, domains, QR destinations, and IP targets.
    default_recs = {
        'no_warning': [
            ('Verify the organization identity before sharing your information.', 'تحقق من هوية الجهة قبل مشاركة معلوماتك.'),
            ('Do not enter sensitive data if you are unsure about the website.', 'لا تدخل بيانات حساسة إذا لم تكن متأكداً من الموقع.'),
        ],
        'use_caution': [
            ('Do not enter passwords.', 'لا تدخل كلمات المرور.'),
            ('Do not share personal information.', 'لا تشارك معلوماتك الشخصية.'),
            ('Verify the source before continuing.', 'تحقق من المصدر قبل المتابعة.'),
        ],
        'potential_threat': [
            ('Do not open the link or any associated file.', 'لا تفتح الرابط أو الملف.'),
            ('Do not enter personal or banking information.', 'لا تدخل بياناتك الشخصية أو البنكية.'),
            ('Do not share this content with others.', 'لا تشارك المحتوى مع الآخرين.'),
        ],
        'critical': [
            ('Stop interacting with this content immediately.', 'أوقف التفاعل مع المحتوى فوراً.'),
            ('Do not download any files linked to it.', 'لا تحمّل أي ملفات مرتبطة به.'),
            ('If you already entered sensitive data, change passwords and take protective steps.', 'إذا أدخلت بيانات حساسة بالفعل، اتخذ إجراءات الحماية المناسبة.'),
        ],
        'inconclusive': [
            ('Handle this content with caution.', 'تعامل مع المحتوى بحذر.'),
            ('Verify the source before continuing.', 'تحقق من المصدر.'),
            ('Retry the scan if a check service was temporarily unavailable.', 'أعد الفحص إذا كانت الخدمة غير متاحة مؤقتاً.'),
        ],
    }
    if scan_kind == 'qr' and state in ('potential_threat', 'use_caution', 'critical'):
        # Make QR advice explicitly mention QR destination caution without replacing severity guidance.
        base = [row[idx] for row in default_recs[state]]
        if state == 'potential_threat':
            base[0] = 'لا تفتح الوجهة المستخرجة من رمز QR.' if locale == 'ar' else 'Do not open the QR code destination.'
        return base
    return [row[idx] for row in default_recs.get(state, default_recs['inconclusive'])]


def _detect_scan_kind(result, scan_kind=None):
    if scan_kind in {'link', 'domain', 'ip', 'file', 'message', 'qr', 'email', 'breach'}:
        return scan_kind
    if 'input_type' in result:
        kind = result.get('input_type')
        if kind == 'domain':
            return 'domain'
        if kind in {'ipv4', 'ipv6'}:
            return 'ip'
        return 'link'
    kind = result.get('scan_type')
    if kind == 'sms':
        return 'message'
    if kind in {'link', 'domain', 'file', 'message', 'qr', 'email', 'breach'}:
        return kind
    return 'link'


def _is_critical(result, evidence, verdict):
    if verdict != 'potential_threat':
        return False
    signals = {item.get('signal') for item in evidence if isinstance(item, dict)}
    if signals & CRITICAL_SIGNALS:
        return True
    providers = ((result.get('url_analysis') or {}).get('reputation') or {}).get('providers') or {}
    vt = providers.get('virustotal') or {}
    counts = vt.get('vendor_counts') or {}
    if isinstance(counts.get('malicious'), int) and counts['malicious'] >= 3:
        return True
    gsb = providers.get('safe_browsing') or {}
    if any(item.get('severity') == 'potential_threat' for item in gsb.get('findings') or []):
        return True
    file_rep = ((result.get('details') or {}).get('reputation') or {}).get('stats') or {}
    if isinstance(file_rep.get('malicious'), int) and file_rep['malicious'] >= 3:
        return True
    return False


def _scanned_item(result, scan_kind, locale):
    labels = UI_COPY[locale]['item_labels']
    label = labels.get(scan_kind, labels['link'])
    details = result.get('details') if isinstance(result.get('details'), dict) else {}

    if 'target' in result and isinstance(result.get('target'), dict):
        target = result['target']
        value = target.get('display_url') or target.get('host') or target.get('registered_domain')
        if isinstance(value, str) and value:
            return {'label': label, 'value': value, 'copyable': True, 'is_ltr': True, 'icon': scan_kind}

    if scan_kind in {'link', 'domain'}:
        value = details.get('registered_domain') or details.get('host')
        if isinstance(value, str) and value:
            return {'label': label, 'value': value, 'copyable': True, 'is_ltr': True, 'icon': scan_kind}

    if scan_kind == 'qr':
        codes = details.get('codes') if isinstance(details.get('codes'), list) else [result]
        first = codes[0] if codes and isinstance(codes[0], dict) else result
        first_details = first.get('details') if isinstance(first.get('details'), dict) else details
        if isinstance(first_details.get('full_url'), str) and first_details['full_url']:
            return {'label': label, 'value': first_details['full_url'], 'copyable': True, 'is_ltr': True, 'icon': 'qr'}
        if isinstance(first_details.get('host'), str) and first_details['host']:
            return {'label': label, 'value': first_details['host'], 'copyable': True, 'is_ltr': True, 'icon': 'qr'}
        qr_type = first_details.get('qr_type') or details.get('qr_type')
        if qr_type == 'WIFI':
            val = 'شبكة Wi-Fi (محتوى مخفي)' if locale == 'ar' else 'Wi-Fi network payload (hidden)'
        elif qr_type == 'MULTIPLE':
            val = 'عدة رموز QR' if locale == 'ar' else 'Multiple QR codes'
        else:
            val = 'رمز QR مفحوص' if locale == 'ar' else 'Checked QR code'
        return {'label': label, 'value': val, 'copyable': False, 'is_ltr': False, 'icon': 'qr'}

    if scan_kind == 'file':
        ext = details.get('file_extension')
        if isinstance(ext, str) and ext.strip():
            val = f'ملف مرفوع ({ext.strip()})' if locale == 'ar' else f'Uploaded file ({ext.strip()})'
        else:
            val = 'ملف مرفوع مفحوص' if locale == 'ar' else 'Checked uploaded file'
        return {'label': label, 'value': val, 'copyable': False, 'is_ltr': False, 'icon': 'file'}

    if scan_kind == 'message':
        val = 'رسالة نصية مفحوصة (لم يُحفظ النص)' if locale == 'ar' else 'Checked message text (not saved)'
        return {'label': label, 'value': val, 'copyable': False, 'is_ltr': False, 'icon': 'message'}

    if scan_kind == 'email':
        val = 'ملف بريد إلكتروني (.eml)' if locale == 'ar' else 'Email message file (.eml)'
        return {'label': label, 'value': val, 'copyable': False, 'is_ltr': False, 'icon': 'email'}

    if scan_kind == 'breach':
        val = 'حساب بريد إلكتروني مفحوص' if locale == 'ar' else 'Checked email account'
        return {'label': label, 'value': val, 'copyable': False, 'is_ltr': False, 'icon': 'breach'}

    val = 'محتوى مفحوص' if locale == 'ar' else 'Scanned item'
    return {'label': label, 'value': val, 'copyable': False, 'is_ltr': False, 'icon': scan_kind}


def _extract_reasons(evidence, state, scan_kind, locale):
    if state in ('no_warning', 'pending'):
        return []
    idx = 1 if locale == 'ar' else 0
    reasons = []
    seen = set()
    for item in evidence:
        if not isinstance(item, dict):
            continue
        sig = item.get('signal')
        if sig in HUMAN_REASONS:
            text = HUMAN_REASONS[sig][idx]
            if text not in seen:
                seen.add(text)
                reasons.append(text)
        if len(reasons) >= 2:
            break
    if not reasons and scan_kind == 'breach' and state in ('potential_threat', 'critical'):
        reasons.append(HUMAN_REASONS['hibp_found'][idx])
    return reasons


def build_simple_report(result, locale='ar', *, scan_kind=None, tool_path='/scan/link',
                        is_expert=False, expert_url=None, expert_inline=False):
    """Build a safe, non-technical report view shared by all scan types."""
    locale = 'en' if locale == 'en' else 'ar'
    kind = _detect_scan_kind(result, scan_kind)
    details = result.get('details') if isinstance(result.get('details'), dict) else {}

    if 'url_analysis' in result and isinstance(result.get('url_analysis'), dict):
        assessment = result.get('assessment') or result['url_analysis']
        verdict = assessment.get('verdict')
        evidence = assessment.get('evidence') or []
        incomplete = (
            result.get('url_analysis', {}).get('status') == 'inconclusive'
            or verdict not in {'potential_threat', 'use_caution', 'no_warning'}
        )
        pending = result.get('status') in {'pending', 'queued', 'running'}
    else:
        pending = (
            result.get('status') in {'pending', 'queued', 'running'}
            or details.get('analysis_status') == 'pending'
        )
        verdict_available = details.get('verdict_available') is not False
        raw_verdict = result.get('threat_level')
        verdict = raw_verdict if verdict_available and raw_verdict in {'potential_threat', 'use_caution', 'no_warning'} else None
        if kind == 'breach' and details.get('lookup_status') == 'inconclusive':
            verdict = None
        if details.get('analysis_status') == 'inconclusive' and verdict is None:
            verdict = None
        evidence = result.get('evidence') if isinstance(result.get('evidence'), list) else []
        incomplete = (
            verdict is None
            or details.get('analysis_status') == 'inconclusive'
            or details.get('inspection_status') == 'inconclusive'
            or details.get('lookup_status') == 'inconclusive'
        )

    if pending:
        state = 'pending'
    elif verdict is None:
        state = 'inconclusive'
    elif verdict == 'potential_threat':
        state = 'critical' if _is_critical(result, evidence, verdict) else 'potential_threat'
    else:
        state = verdict

    meta = STATE_META[state]
    copy = UI_COPY[locale]

    title = meta['title'][locale]
    description = meta['description'][locale]
    final_title = meta['final_title'][locale]
    final_text = meta['final_text'][locale]

    # Tailor breach wording so email addresses are never labelled as malicious links.
    if kind == 'breach':
        if state == 'no_warning':
            title = 'لم يُرصد تسريب في السجلات المفحوصة' if locale == 'ar' else 'No exposure found in checked records'
            description = (
                'لم تُظهر الفحوص المكتملة وجود هذا البريد في التسريبات المفحوصة.'
                if locale == 'ar'
                else 'Completed checks did not find this address in the checked breach records.'
            )
            final_text = (
                'لم يظهر الحساب في التسريبات المفحوصة، لكن يُنصح دائماً بحماية كلمة المرور.'
                if locale == 'ar'
                else 'No exposure appeared in checked breaches, though strong password hygiene remains important.'
            )
        elif state in {'potential_threat', 'critical'}:
            title = 'تنبيه! ظهر البريد في تسريبات بيانات' if locale == 'ar' else 'Alert! Account appeared in data breaches'
            description = (
                'ظهرت سجلات تشير إلى تعرض بيانات مرتبطة بهذا البريد في تسريبات معروفة.'
                if locale == 'ar'
                else 'Records indicate data associated with this email appeared in known breaches.'
            )
            final_text = (
                'ننصحك بتغيير كلمة المرور فوراً وتفعيل التحقق بخطوتين.'
                if locale == 'ar'
                else 'We strongly recommend changing your password immediately and enabling two-factor authentication.'
            )

    return {
        'mode': 'simple',
        'scan_kind': kind,
        'state': state,
        'tone': meta['tone'],
        'verdict': verdict,
        'color': meta['color'],
        'rgb': meta['rgb'],
        'icon': meta['icon'],
        'title': title,
        'description': description,
        'reasons_title': copy['reasons_title'],
        'reasons': _extract_reasons(evidence, state, kind, locale),
        'scanned_item': _scanned_item(result, kind, locale),
        'recommendations_title': copy['recommendations_title'],
        'recommendations': _recommendations_for(kind, state, locale),
        'final_title': final_title,
        'final_text': final_text,
        'incomplete': incomplete,
        'scan_another_label': copy['scan_another'],
        'scan_another_url': tool_path or '/scan/link',
        'expert_allowed': bool(is_expert),
        'expert_label': copy['view_expert'],
        'expert_url': expert_url,
        'expert_inline': bool(expert_inline),
        'copy_label': copy['copy'],
        'copied_label': copy['copied'],
        'privacy_note': copy['privacy_note'],
    }


def simple_api_payload(result, locale='ar', *, scan_kind=None):
    """Sanitized JSON projection for non-expert callers; omits all technical telemetry."""
    view = build_simple_report(result, locale, scan_kind=scan_kind, is_expert=False)
    return {
        'mode': 'simple',
        'scan_kind': view['scan_kind'],
        'verdict': view['verdict'],
        'state': view['state'],
        'title': view['title'],
        'description': view['description'],
        'scanned_item': {
            'label': view['scanned_item']['label'],
            'value': view['scanned_item']['value'],
            'copyable': view['scanned_item']['copyable'],
        },
        'reasons': view['reasons'],
        'recommendations': view['recommendations'],
        'final_decision': {
            'title': view['final_title'],
            'text': view['final_text'],
        },
        'incomplete': view['incomplete'],
    }
