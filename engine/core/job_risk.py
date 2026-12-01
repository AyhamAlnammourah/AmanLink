"""Versioned, allowlisted projection of actual scanner findings for job history."""
from datetime import datetime, timezone


VERDICTS = {'no_warning': 0, 'use_caution': 1, 'potential_threat': 2}
STATUSES = {'completed', 'reported', 'not_requested', 'not_configured', 'pending', 'unavailable',
            'failed', 'inconclusive', 'not_applicable', 'not_supported', 'no_finding', 'partial', 'not_found'}
SOURCES = {'safe_browsing', 'virustotal', 'gemini', 'cloudflare_workers_ai'}
SIGNALS = {
    'http': ('The supplied URL uses HTTP. This check does not establish the destination’s behavior.',
             'يستخدم الرابط المُدخل HTTP. لا يحدد هذا الفحص سلوك الوجهة.'),
    'shortener': ('The URL uses a recognized link shortener, which can obscure the final destination.',
                  'يستخدم الرابط خدمة اختصار معروفة قد تخفي الوجهة النهائية.'),
    'userinfo': ('The URL contains a user-information component before its host.',
                 'يتضمن الرابط جزءاً لمعلومات المستخدم قبل اسم المضيف.'),
    'ip_host': ('The URL names an IP address as the host.', 'يستخدم الرابط عنوان IP كمضيف.'),
    'dangerous_scheme': ('The supplied address uses a scheme that can contain active content.',
                         'يستخدم العنوان المدخل مخططاً قد يحتوي على محتوى نشط.'),
    'encoded_authority': ('The host portion of the URL uses encoded characters.', 'يتضمن جزء المضيف في الرابط محارف مرمّزة.'),
    'idn_homoglyph': ('The local rules found a visually confusable domain name.', 'رصدت القواعد المحلية اسماً لنطاق متشابهاً بصرياً.'),
    'typosquatting': ('The local rules found a domain similar to a known reference.', 'رصدت القواعد المحلية نطاقاً شبيهاً بمرجع معروف.'),
    'address_structure': ('The URL analysis recorded an address-structure signal.', 'رصد تحليل الرابط مؤشراً في بنية العنوان.'),
    'identity': ('A local rule identified a sender or identity signal.', 'رصدت قاعدة محلية مؤشراً يتعلق بالهوية أو المُرسل.'),
    'pressure': ('A local rule identified a pressure or urgency signal.', 'رصدت قاعدة محلية مؤشراً للضغط أو الاستعجال.'),
    'action': ('A local rule identified a requested action.', 'رصدت قاعدة محلية إجراءً مطلوباً.'),
    'sensitive_request': ('The message asks for sensitive information such as a verification code, card security code or password.',
                          'تطلب الرسالة معلومة سرّية مثل رمز التحقق أو رمز أمان البطاقة أو كلمة المرور.'),
    'destination': ('A local rule observed a destination or link signal.', 'رصدت قاعدة محلية مؤشراً في وجهة أو رابط.'),
    'provider': ('A completed external check returned a finding for this scan scope.', 'أعاد فحص خارجي مكتمل نتيجةً ضمن نطاق هذا الفحص.'),
    'provider_no_finding': ('The completed provider check returned no warning.', 'لم يُرجع فحص المزوّد المكتمل تحذيراً.'),
    'local_model': ('The configured supplemental model reported a threshold finding.', 'أبلغ النموذج الإضافي المُعدّ عن مؤشر بلغ العتبة.'),
    'apg_message_advisory': ('The local APG model found patterns associated with phishing in its synthetic training data.',
                             'رصد نموذج APG المحلي أنماطًا مرتبطة بالتصيّد في بيانات تدريبه الاصطناعية.'),
    'tls_verification_failed': ('Certificate verification failed during the permitted connection check.', 'تعذّر التحقق من الشهادة خلال فحص الاتصال المصرّح به.'),
    'ip_address_scope': ('The input was classified as an IP address. Its scope alone cannot establish a safety verdict.', 'صُنّف المدخل عنوان IP. لا يحدد نطاقه وحده نتيجة الأمان.'),
    'local_rules': ('The retained decision uses the existing local scanner rule thresholds.', 'يستند القرار المحفوظ إلى عتبات قواعد الفاحص المحلي.'),
    'local_scope': ('The local scanner completed within its stated rule coverage.', 'أكمل الفاحص المحلي عمله ضمن نطاق تغطية قواعده.'),
}


def assessment_for_job(kind, response, consent):
    coverage = {}
    decisions = {}
    evidence = {}

    def check(source, status):
        if status == 'complete':
            status = 'completed'
        coverage[source] = status if isinstance(status, str) and status in STATUSES else 'inconclusive'

    def contribute(source, verdict):
        if isinstance(verdict, str) and verdict in VERDICTS:
            last = decisions.get(source)
            if last is None or VERDICTS[verdict] > VERDICTS[last]:
                decisions[source] = verdict

    def record(signal, source, verdict=None):
        en, ar = SIGNALS[signal]
        key = signal, source, verdict
        if key in evidence:
            evidence[key]['observations'] += 1
        elif len(evidence) < 40:
            evidence[key] = {'signal': signal, 'source': source, 'verdict': verdict,
                             'explanation': {'en': en, 'ar': ar}, 'observations': 1}

    def provider(source, status, findings):
        completed = status in ('completed', 'reported', 'no_finding')
        if not completed:
            check(source, status)
            return
        accepted = [level for level in findings if isinstance(level, str) and level in VERDICTS]
        check(source, 'no_finding' if set(accepted) == {'no_warning'} or status == 'no_finding' else 'completed')
        for level in dict.fromkeys(accepted):
            contribute(source, level)
            record('provider_no_finding' if level == 'no_warning' else 'provider', source, level)

    def local(items, verdict, status, is_url):
        check('local_rules', status)
        if status == 'completed':
            contribute('local_rules', verdict)
            if verdict in VERDICTS:
                record('local_rules', 'local_rules', verdict)
        for item in items[:200]:
            if not isinstance(item, dict) or not isinstance(item.get('explanation'), dict):
                continue
            signal = item.get('signal')
            if signal == 'local_model_threshold':
                level = item.get('severity')
                if level in VERDICTS:
                    record('local_model', 'local_model', level)
                    contribute('local_model', level)
            elif signal == 'apg_message_advisory':
                record(signal, 'apg_message_model')
            elif signal in ('ip_address_scope', 'tls_verification_failed'):
                record(signal, 'local_rules')
            elif item.get('source') not in SOURCES and signal != 'optional_ai_quote':
                group = 'local_scope'
                if signal not in ('scope', 'no_matches', 'invalid_input', 'configuration_unavailable'):
                    if is_url:
                        group = signal if signal in ('http', 'shortener', 'userinfo', 'ip_host', 'dangerous_scheme',
                            'encoded_authority', 'idn_homoglyph', 'typosquatting') else 'address_structure'
                    elif item.get('stage') in ('identity', 'pressure', 'action', 'destination'):
                        group = 'sensitive_request' if signal == 'sensitive_request' else item['stage']
                level = item.get('severity')
                record(group, 'local_rules', level if isinstance(level, str) and level in VERDICTS else None)

    if kind == 'target':
        url = response['url_analysis']
        local(url.get('evidence', []), url.get('verdict'), url['status'], True)
        reputation = url.get('reputation', {})
        report = reputation.get('providers', {})
        check('url_reputation', reputation.get('status'))
        for source in ('safe_browsing', 'virustotal'):
            if source in report:
                raw = report[source]
                provider(source, raw.get('status'), [item.get('severity') for item in raw.get('findings', [])])
        redirect = response['redirect_chain']
        check('http_observation', redirect['status'])
        if redirect.get('reason') == 'certificate_verification_failed':
            contribute('http_observation', 'use_caution')
            record('tls_verification_failed', 'http_observation', 'use_caution')
        for name in ('dns', 'registration', 'reputation'):
            check('domain_reputation' if name == 'reputation' else name, response['domain_info'][name]['status'])
        check('ip_scope', response['ip_info']['status'])
    else:
        details = response.get('details', {})
        verdict = response.get('threat_level')
        if kind == 'link':
            state = 'inconclusive' if details.get('verdict_available') is False else 'completed'
            local(response.get('evidence', []), details.get('lexical_verdict', verdict), state, True)
            for source in ('safe_browsing', 'virustotal'):
                row = next((item for item in details.get('reputation_checks', []) if item['source'] == source), {})
                status = row.get('status', 'inconclusive' if consent.get('user_consent') else 'not_requested')
                provider(source, status, [item.get('severity') for item in response.get('evidence', [])
                                          if item.get('source') == source])
        else:
            state = 'inconclusive' if details.get('analysis_status') == 'inconclusive' else 'completed'
            local(response.get('evidence', []), details.get('local_verdict', verdict), state, False)
            gemini = details.get('gemini', {}).get('status')
            if gemini == 'ok':
                readings = [item.get('severity') for item in response.get('indicators', [])
                            if item.get('source') in (None, 'Optional Gemini opinion') and not item.get('signal')]
                provider('gemini', 'completed', readings)
            else:
                check('gemini', gemini or ('inconclusive' if consent.get('user_consent') else 'not_requested'))
            check('cloudflare_workers_ai', details.get('cloudflare_workers_ai', {}).get('status', 'not_requested'))
            if 'apg_message_model' in details:
                check('apg_message_model', details['apg_message_model'].get('status'))
        model_status = details.get('local_model', {}).get('status', 'not_configured')
        check('local_model', 'completed' if model_status == 'ok' else model_status)
    check('isolated_browser', 'not_supported')
    verdict = max(decisions.values(), key=VERDICTS.get, default=None)
    return {'version': 'job_risk_v1', 'verdict': verdict,
            'at': datetime.now(timezone.utc).isoformat(timespec='milliseconds'),
            'inputs': [{'source': source, 'verdict': level} for source, level in decisions.items()],
            'evidence': list(evidence.values()),
            'coverage': [{'source': source, 'status': status} for source, status in coverage.items()]}
