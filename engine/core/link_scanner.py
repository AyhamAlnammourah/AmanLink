"""Offline lexical URL rules. Scores are policy weights, never ML probabilities."""
import ipaddress
import hashlib
import json
import re
from urllib.parse import urlsplit, urlunsplit, unquote
import idna
from tldextract import TLDExtract
from core.models import build_response, ThreatLevel
from core.link_identity import rules_config, reference_entities, skeleton, edit_distance, scripts
from core.scan_progress import scan_progress

# Correlated structural observations cannot independently establish a warning.
WEAK_CONTEXT = frozenset({'suspicious_tld', 'deep_subdomains', 'many_hyphens',
    'many_digits', 'long_url', 'sensitive_keywords', 'odd_port', 'brand_path'})

_extract_domain = TLDExtract(suffix_list_urls=(), cache_dir=None)
CATALOG = {
    'http': ('HTTP Address: Connection Caution', 'تنبيه اتصال HTTP', 'The supplied address uses unencrypted HTTP; it may redirect, but no connection was tested. HTTP alone does not establish phishing.', 'يستخدم العنوان HTTP غير المشفّر؛ قد يعيد التوجيه لكن الاتصال لم يُختبر. لا يثبت HTTP وحده التصيّد.'),
    'ip_host': ('IP-based URL', 'رابط بعنوان IP', 'The host is a literal IP address rather than a domain; legitimate services can also use IP addresses.', 'المضيف عنوان IP مباشر بدل اسم نطاق؛ قد تستخدمه خدمات مشروعة أيضًا.'),
    'shortener': ('Shortened URL', 'رابط مختصر', 'The host matches the configured shortener list; the destination was not expanded.', 'يطابق المضيف قائمة خدمات الاختصار المضبوطة؛ لم تُوسّع الوجهة.'),
    'suspicious_tld': ('Configured TLD watchlist', 'امتداد ضمن قائمة المراقبة', 'The suffix matches a configurable local watchlist; this is weak context, not proof of abuse.', 'يطابق الامتداد قائمة مراقبة محلية قابلة للضبط؛ هذا سياق ضعيف وليس دليل إساءة.'),
    'deep_subdomains': ('Excessive Subdomains', 'نطاقات فرعية عميقة', 'The subdomain depth exceeds the configured threshold; complex legitimate hosts also exist.', 'يتجاوز عمق النطاقات الفرعية الحد المضبوط؛ توجد مضيفات مشروعة معقّدة أيضًا.'),
    'many_hyphens': ('Many hostname hyphens', 'شرطات كثيرة في المضيف', 'The host contains at least the configured number of hyphens; this alone does not establish fraud.', 'يحتوي المضيف عددًا من الشرطات يبلغ الحد المضبوط؛ لا يثبت ذلك وحده الاحتيال.'),
    'many_digits': ('Many hostname digits', 'أرقام كثيرة في المضيف', 'The host contains at least the configured number of digits; numbered services may be legitimate.', 'يحتوي المضيف عددًا من الأرقام يبلغ الحد المضبوط؛ قد تكون الخدمات المرقّمة مشروعة.'),
    'long_url': ('Unusually Long URL', 'رابط طويل', 'URL length exceeds the configured threshold; legitimate search and tracking URLs may also be long.', 'يتجاوز طول الرابط الحد المضبوط؛ قد تطول روابط البحث والتتبع المشروعة أيضًا.'),
    'sensitive_keywords': ('Account-related keywords', 'كلمات متعلقة بالحساب', 'Account-related words were found as URL tokens; these common words carry only a small weight.', 'ظهرت كلمات متعلقة بالحساب كمقاطع في الرابط؛ لهذه الكلمات الشائعة وزن صغير فقط.'),
    'userinfo': ('@ Redirect Detected', 'جزء معلومات مستخدم قد يخفي الوجهة', 'The authority contains userinfo before @; the actual host is after the final @. No redirect was followed and userinfo was removed.', 'يحتوي جزء الجهة معلومات مستخدم قبل @؛ المضيف الفعلي بعد آخر @. لم يُتبع تحويل وحُذفت معلومات المستخدم.'),
    'encoded_authority': ('Encoded Characters', 'فواصل مرمّزة في الجهة', 'Encoded URL delimiters occur in the authority, not an ordinary encoded path or query.', 'توجد فواصل روابط مرمّزة في جزء الجهة، وليست مجرد مسار أو استعلام مرمّز عادي.'),
    'odd_port': ('Unusual website port', 'منفذ ويب غير معتاد', 'The explicit port is outside the configured standard list; development services can legitimately use other ports.', 'المنفذ الصريح خارج القائمة القياسية المضبوطة؛ قد تستخدم خدمات التطوير منافذ أخرى بصورة مشروعة.'),
    'brand_subdomain': ('Possible Brand Impersonation', 'اسم جهة في نطاق فرعي مختلف', 'A reference brand token appears in a subdomain outside its listed official domains; legitimate references are possible.', 'ظهر اسم جهة مرجعية في نطاق فرعي خارج نطاقاتها الرسمية المدرجة؛ قد توجد إحالات مشروعة.'),
    'brand_path': ('Brand token in foreign path', 'اسم جهة في مسار نطاق مختلف', 'A reference brand token appears in the path outside its listed official domains; documentation and federated sign-in can also do this.', 'ظهر اسم جهة مرجعية في مسار خارج نطاقاتها الرسمية المدرجة؛ قد يحدث ذلك في التوثيق وتسجيل الدخول الموحّد أيضًا.'),
    'typosquatting': ('Possible domain typo imitation', 'تشابه إملائي محتمل في النطاق', 'A registered-domain label is within the configured edit distance of a referenced official label; resemblance does not prove intent.', 'تختلف تسمية النطاق المسجّل عن تسمية رسمية مرجعية بمسافة تحرير ضمن الحد المضبوط؛ لا يثبت التشابه النية.'),
    'idn_homoglyph': ('Possible IDN brand lookalike', 'تشابه بصري محتمل مع نطاق جهة', 'An internationalized registered domain has the same Unicode confusable skeleton as a reference official domain; this is a resemblance check, not an identity proof.', 'للنطاق الدولي المسجّل الهيكل البصري الملتبس نفسه لنطاق رسمي مرجعي وفق بيانات Unicode؛ هذا فحص تشابه وليس إثبات هوية.'),
    'idn': ('Internationalized domain', 'نطاق دولي', 'IDN/punycode encoding was observed; internationalized names are legitimate and this observation has no risk weight by default.', 'لوحظ ترميز نطاق دولي أو Punycode؛ الأسماء الدولية مشروعة ولا وزن خطورة لهذه الملاحظة افتراضيًا.'),
    'mixed_script': ('Multiple scripts in domain label', 'أكثر من نظام كتابة في تسمية النطاق', 'The domain label contains multiple recognized script families; this is informational without a reference-domain lookalike match.', 'تتضمن تسمية النطاق أكثر من نظام كتابة معروف؛ هذه معلومة محايدة دون تطابق بصري مع نطاق مرجعي.'),
    'dangerous_scheme': ('Executable or embedded URL scheme', 'مخطط رابط تنفيذي أو مضمّن', 'This is a javascript: or data: value, not an ordinary website link; it was not executed or sent to reputation services.', 'هذه قيمة javascript: أو data: وليست رابط موقع عاديًا؛ لم تُنفّذ ولم تُرسل إلى خدمات السمعة.'),
    'no_matches': ('No Local Red Flags', 'لا توجد قواعد تحذير مطابقة', 'No weighted warning rule matched; the destination, DNS and domain age were not checked and safety is not guaranteed.', 'لم تطابق قواعد تحذير موزونة؛ لم تُفحص الوجهة أو DNS أو عمر النطاق، ولا يُضمن الأمان.'),
    'invalid_input': ('Invalid Website Address', 'عنوان موقع غير صالح', 'This input could not be interpreted as a valid website authority; analysis is inconclusive, not a phishing determination.', 'تعذّر تفسير الإدخال كجهة موقع صالحة؛ التحليل غير حاسم وليس حكمًا بالتصيّد.'),
}


def scan_link(url: str, rules=None, entities=None) -> dict:
    try:
        return _scan_link(url, rules_config(rules), entities)
    except (OSError, ValueError, TypeError, KeyError, UnicodeError):
        signal = {'id': 'configuration_unavailable', 'signal': 'configuration_unavailable', 'weight': 0,
                  'label': 'Offline analysis unavailable', 'label_ar': 'التحليل المحلي غير متاح',
                  'explanation': {'en': 'Offline rule or reference data could not be used; no safety conclusion is available.',
                                  'ar': 'تعذّر استخدام القواعد أو البيانات المرجعية المحلية؛ لا يتوفر استنتاج بشأن الأمان.'},
                  'source': 'Offline rule/reference availability'}
        result = build_response('link', ThreatLevel.USE_CAUTION, signal['explanation']['en'], details={
            'input_valid': False, 'analysis_status': 'inconclusive', 'external_apis_used': [], 'verdict_available': False})
        result.update(summary_ar=signal['explanation']['ar'], evidence=[signal], signals=[signal])
        result['indicators'] = [{'label': signal['label'], 'detail': signal['explanation']['en'], 'severity': 'use_caution', **signal}]
        return result


def _scan_link(url, config, supplied):
    signals = []
    reference, registry = reference_entities(config, supplied)

    def add(key, observed=None, source='Local lexical rule / docs/LINK_RULES_DESIGN.md'):
        if any(item['id'] == key for item in signals):
            return
        label, label_ar, en, ar = CATALOG[key]
        signals.append({'id': key, 'signal': key, 'weight': config['weights'][key], 'label': label,
                        'label_ar': label_ar, 'explanation': {'en': en, 'ar': ar}, 'source': source,
                        **({'observed': observed} if observed is not None else {})})

    value = url.strip() if isinstance(url, str) else ''
    details = {'input_valid': False, 'analysis_status': 'ok', 'connection_check': 'Not performed',
               'analysis_scope': 'Offline lexical URL rules; destination never visited',
               'host_checks': {'dns': 'not_performed', 'domain_age': 'not_performed'},
               'registry_source': registry, 'reference_entity_count': len(reference),
               'rule_config_sha256': hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest(),
               'reference_sha256': hashlib.sha256(json.dumps(reference, sort_keys=True).encode()).hexdigest(),
               'external_apis_used': []}
    if re.match(r'^(?:javascript|data):', value, re.I):
        add('dangerous_scheme')
        details['features'] = {'url_length': len(value), 'scheme': value.split(':', 1)[0].lower()}
        return finish(signals, details, config)
    if not value or len(value) > 8192 or re.search(r'[\x00-\x20\x7f]', value) or '\\' in value:
        add('invalid_input')
        details['analysis_status'] = 'inconclusive'
        return finish(signals, details, config)
    explicit = re.match(r'^([a-z][a-z0-9+.-]*):', value, re.I)
    bare_port = re.match(r'^[^/?#]+:\d+(?:[/?#]|$)', value)
    inferred = not explicit or bool(bare_port)
    parse_value = 'https:' + value if value.startswith('//') else 'https://' + value if inferred else value
    try:
        parsed = urlsplit(parse_value)
        if parsed.scheme.lower() not in ('https', 'http'):
            raise ValueError()
        host_raw = (parsed.hostname or '').rstrip('.')
        port = parsed.port
        if not host_raw or port == 0 or len(host_raw) > 253:
            raise ValueError()
        userinfo = '@' in parsed.netloc
        if userinfo:
            add('userinfo')
        if re.search(r'%(?:25)*(?:2f|40|5c|3a)', parsed.netloc, re.I):
            add('encoded_authority')
        try:
            ipaddress.ip_address(host_raw)
            host = host_raw.lower()
            unicode_host = host
            ip_host = True
        except ValueError:
            host = idna.encode(host_raw, uts46=True, transitional=False).decode('ascii').lower()
            unicode_host = idna.decode(host)
            ip_host = False
            if '.' not in host:
                raise ValueError()
        suffix = _extract_domain(host) if not ip_host else None
        registered = (suffix.domain + '.' + suffix.suffix) if suffix and suffix.suffix else (host if not ip_host else '')
        subdomain = suffix.subdomain if suffix and suffix.suffix else ''
        label = suffix.domain if suffix and suffix.suffix else ''
        unicode_registered = idna.decode(registered) if registered else ''
        unicode_label = idna.decode(label) if label else ''
        # Rebuild without userinfo. Never return or forward URL credentials.
        authority = ('[' + host + ']') if ':' in host else host
        if port is not None:
            authority += ':' + str(port)
        normalized = urlunsplit((parsed.scheme.lower(), authority, parsed.path, parsed.query, parsed.fragment))
    except (ValueError, UnicodeError, idna.IDNAError):
        add('invalid_input')
        details['analysis_status'] = 'inconclusive'
        return finish(signals, details, config)

    features = {'url_length': len(value), 'dot_count': value.count('.'), 'host_dot_count': host.count('.'),
                'hyphen_count': value.count('-'), 'host_hyphen_count': unicode_host.count('-'),
                'digit_count': sum(char.isascii() and char.isdigit() for char in value),
                'host_digit_count': sum(char.isascii() and char.isdigit() for char in unicode_host),
                'subdomain_depth': len(subdomain.split('.')) if subdomain else 0,
                'userinfo': userinfo, 'idn': 'xn--' in host, 'port': port,
                'script_families': scripts(unicode_label)}
    scan_progress('url_parsed')
    token_text = unquote(subdomain + '/' + parsed.path).casefold()
    keywords = sorted(set(config['keywords']) & set(re.findall(r'[a-z]+', unquote(host + parsed.path).lower())))
    features['sensitive_keywords'] = keywords
    if parsed.scheme.lower() == 'http':
        add('http')
    if ip_host:
        add('ip_host')
    if host in config['shorteners']:
        add('shortener')
    if host.rsplit('.', 1)[-1] in [item.lower().lstrip('.') for item in config['suspicious_tlds']]:
        add('suspicious_tld', host.rsplit('.', 1)[-1])
    for key, matched, observed in [
        ('deep_subdomains', features['subdomain_depth'] > config['limits']['subdomain_depth'], features['subdomain_depth']),
        ('many_hyphens', features['host_hyphen_count'] >= config['limits']['host_hyphens'], features['host_hyphen_count']),
        ('many_digits', features['host_digit_count'] >= config['limits']['host_digits'], features['host_digit_count']),
        ('long_url', len(value) > config['limits']['url_length'], len(value)),
        ('sensitive_keywords', bool(keywords), keywords),
        ('odd_port', port is not None and port not in config['standard_ports'], port),
        ('idn', features['idn'], None),
        ('mixed_script', len(features['script_families']) > 1, features['script_families']),
    ]:
        if matched:
            add(key, observed)
    scan_progress('url_features_checked')
    for entity in reference:
        domains = entity['official_domains']
        if any(host == official or host.endswith('.' + official) for official in domains):
            continue
        official_labels = {_extract_domain(official).domain for official in domains}
        compact_name = re.sub(r'[\W_]+', '', entity['name'].casefold())
        aliases = {value.casefold() for value in entity['aliases']} or {value for value in official_labels if value in compact_name}
        typo_labels = {value for value in official_labels if value in aliases or value == compact_name}
        # An exact registered label is not proof of ownership, but isn't a typo.
        for key, text in [('brand_subdomain', subdomain), ('brand_path', unquote(parsed.path))]:
            if any(alias != label and re.search(r'(?<![\w])' + re.escape(alias) + r'(?![\w])', text, re.I) for alias in aliases):
                add(key, {'entity': entity['name']}, entity['source'])
        if features['idn'] and unicode_registered and any(skeleton(unicode_registered) == skeleton(idna.decode(official)) for official in domains):
            add('idn_homoglyph', {'entity': entity['name']}, 'Unicode UTS #39 / ' + entity['source'])
        elif label and not label.startswith('xn--') and label not in official_labels:
            for official_label in typo_labels:
                if len(official_label) >= config['limits']['min_typo_label'] and abs(len(label) - len(official_label)) <= config['limits']['max_edit_distance']:
                    distance = edit_distance(label, official_label)
                    if 0 < distance <= config['limits']['max_edit_distance']:
                        add('typosquatting', {'entity': entity['name'], 'edit_distance': distance}, entity['source'])
                        break
    scan_progress('domain_identity_checked')
    if not signals:
        add('no_matches')
    details.update(input_valid=not userinfo, url=normalized, original_url=normalized if userinfo else value,
                   host=host, registered_domain=registered, unicode_host=unicode_host,
                   scheme=parsed.scheme.lower(), scheme_inferred=inferred, features=features)
    return finish(signals, details, config)


def finish(signals, details, config):
    thresholds = config['thresholds']
    raw_score = sum(item['weight'] for item in signals)
    weak_score = sum(item['weight'] for item in signals if item['id'] in WEAK_CONTEXT)
    cap = min(2, max(0, thresholds['use_caution'] - 1))
    factor = min(1, cap / weak_score) if weak_score else 1
    for item in signals:
        item['context_only'] = item['id'] in WEAK_CONTEXT
        item['effective_weight'] = item['weight'] * (factor if item['context_only'] else 1)
    score = raw_score - weak_score + min(weak_score, cap)
    level = 'potential_threat' if score >= thresholds['potential_threat'] else 'use_caution' if score >= thresholds['use_caution'] else 'no_warning'
    if details['analysis_status'] == 'inconclusive':
        level = 'use_caution'
    summaries = {
        'no_warning': ('No weighted warning threshold was reached; these offline checks do not guarantee safety.',
                       'لم تبلغ المؤشرات عتبة التحذير الموزونة؛ لا تضمن هذه الفحوص المحلية الأمان.'),
        'use_caution': ('Offline URL rules indicate caution; review the evidence and verify the destination independently.',
                        'تستدعي قواعد الروابط المحلية الحذر؛ راجع الأدلة وتحقّق من الوجهة بصورة مستقلة.'),
        'potential_threat': ('The URL reached the potential-threat threshold of the offline rule set; this is guidance, not proof of phishing.',
                             'بلغ الرابط عتبة التهديد المحتمل في القواعد المحلية؛ هذا إرشاد وليس إثبات تصيّد.')}
    en, ar = summaries[level]
    if [item['id'] for item in signals] == ['http']:
        en = 'The supplied address uses HTTP. Connection caution applies; no other local warning signs were found.'
        ar = 'يستخدم العنوان HTTP. يلزم الحذر بشأن الاتصال؛ لم تظهر مؤشرات تحذير محلية أخرى.'
    if details['analysis_status'] == 'inconclusive':
        en, ar = CATALOG['invalid_input'][2:]
    details.update(lexical_score=score, raw_lexical_score=raw_score, weak_context_cap=cap,
                   lexical_verdict=level, score_thresholds=thresholds,
                   rule_set='contextual_lexical_v2', weighted_signals=signals,
                   verdict_available=details['analysis_status'] == 'ok')
    result = build_response('link', ThreatLevel(level), en, details=details)
    result.update(summary_ar=ar, evidence=signals, signals=signals)
    result['indicators'] = [{**item, 'detail': item['explanation']['en'],
        'severity': level if item['weight'] > 0 and not item['context_only'] else 'no_warning'} for item in signals]
    return result

