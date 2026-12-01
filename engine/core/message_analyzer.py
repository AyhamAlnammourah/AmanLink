"""Configurable offline Arabic/Jordanian/English rules, never sender authentication."""
import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

from core.link_scanner import scan_link
from core.link_identity import reference_entities, rules_config
from core.message_normalization import normalize_with_spans, original_span, normalize_phone
from core.models import build_response, ThreatLevel
from core.local_fraud import evaluate_packs, STATEMENT_CONTEXT
from core.scan_progress import scan_progress

RULES_PATH = Path(__file__).resolve().parent.parent / 'data' / 'message_rules.json'
URLS = re.compile(r'https?://[^\s<>"\u200b]+|www\.[^\s<>"\u200b]+|(?<![\w@])(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+(?:[a-z]{2,63})(?:[:/@?#][^\s<>"\u200b]*)?', re.IGNORECASE)
PHONES = re.compile(r'(?<!\w)(?:\+|00)?\d[\d ()-]{5,20}\d(?!\w)')


@lru_cache(maxsize=8)
def _read_rules(path, stamp, size):
    if size > 128000:
        raise ValueError('rules too large')
    return json.loads(Path(path).read_text(encoding='utf-8'))


def config_rules(override=None):
    if override is None:
        stat = RULES_PATH.stat()
        config = _read_rules(str(RULES_PATH), stat.st_mtime_ns, stat.st_size)
    else:
        config = override
    if config['stages'] != ['identity', 'pressure', 'action', 'destination']:
        raise ValueError('invalid stages')
    if not 1 <= config['max_per_rule'] <= 10 or not 1 <= config['max_evidence'] <= 200:
        raise ValueError('invalid limits')
    for rule in config['rules'] + config['combinations']:
        if rule['severity'] not in ('no_warning', 'use_caution', 'potential_threat') or rule['stage'] not in config['stages']:
            raise ValueError('invalid rule')
        if any(not isinstance(rule[key].get(lang), str) or not rule[key][lang] for key in ('label', 'explanation') for lang in ('ar', 'en')):
            raise ValueError('missing translation')
    return config


def analyze_message(text: str, source: str = 'other', qr_urls=None, rules=None, qr_coverage_limited=False) -> dict:
    try:
        return _analyze(text, source, qr_urls or [], config_rules(rules), qr_coverage_limited)
    except (OSError, ValueError, TypeError, KeyError, re.error):
        en, ar = 'Message analysis is inconclusive because local rule/reference data is unavailable.', 'تحليل الرسالة غير حاسم لتعذّر استخدام القواعد أو المراجع المحلية.'
        result = build_response('message', ThreatLevel.USE_CAUTION, en, details={
            'analysis_status': 'inconclusive', 'evidence': [], 'links': [], 'links_analyzed': 0,
            'links_found': 0, 'external_apis_used': [], 'qr_comparison': {'status': 'not_present'},
            'limitations': [en], 'language': 'unavailable'})
        item = {'signal': 'rules_unavailable', 'explanation': {'en': en, 'ar': ar}, 'source': 'Local rule availability'}
        result.update(summary_ar=ar, evidence=[item])
        result['indicators'] = [{'label': 'Local check unavailable', 'detail': en, 'severity': 'use_caution', **item}]
        return result


def scan_message(text, source='other', qr_urls=None, *, qr_coverage_limited=False):
    from core.apg_message_model import apply_message_advisory

    result = analyze_message(text, source, qr_urls, qr_coverage_limited=qr_coverage_limited)
    return apply_message_advisory(result, text)


def _analyze(text, source, qr_urls, config, qr_coverage_limited=False):
    if not isinstance(text, str) or len(text) > 10000 or (not text.strip() and not qr_urls):
        raise ValueError('invalid input')
    normalized, mapping = normalize_with_spans(text)
    evidence, indicators, links, qr_links = [], [], [], []
    features = set()
    def add(signal, kind, stage, label, label_ar, en, ar, severity='no_warning', start=-1, end=-1, origin='Local language rule'):
        item = {'signal': signal, 'kind': kind, 'stage': stage, 'label': label, 'label_ar': label_ar,
                'quote': text[start:end] if start >= 0 else '', 'start': start, 'end': end,
                'severity': severity, 'origin': origin, 'source': origin,
                'explanation': {'en': en, 'ar': ar}}
        evidence.append(item)
        features.update((signal, kind))
        if severity != 'no_warning':
            indicators.append({**item, 'detail': en})
        return item

    # URLs are analyzed from the original text, not lowercased/rewritten paths.
    url_ranges = []
    seen = set()
    for match in URLS.finditer(normalized):
        begin, end = original_span(text, mapping, match.start(), match.end())
        original = text[begin:end].rstrip('.,،؛;!?؟)]}')
        end = begin + len(original)
        url_ranges.append((match.start(), match.end()))
        if original in seen:
            continue
        seen.add(original)
        if len(links) >= 5:
            continue
        checked = scan_link(original)
        data = checked['details']
        links.append({'url': data.get('url', original), 'host': data.get('host', ''),
                      'registered_domain': data.get('registered_domain', ''), 'threat_level': checked['threat_level'],
                      'indicators': checked['indicators'], 'start': begin, 'end': end})
        add('visible_link', 'destination', 'destination', 'Visible destination', 'وجهة ظاهرة',
            'A visible URL was analyzed offline; no destination was visited.',
            'حُلّل رابط ظاهر محليًا؛ لم تُزر أي وجهة.', checked['threat_level'], begin, end, 'Local URL analysis')
        features.add('destination_link')
        if checked['threat_level'] != 'no_warning':
            features.add('flagged_destination')
    masked = list(normalized)
    for start, end in url_ranges:
        masked[start:end] = ' ' * (end-start)
    masked = ''.join(masked)
    negation = re.compile(config['negation_pattern'], re.I)
    suppressed = 0
    for rule in config['rules']:
        count = 0
        for match in re.finditer(rule['pattern'], masked, re.I):
            if count >= config['max_per_rule']:
                break
            prefix=masked[max(0, match.start()-90):match.start()]
            if rule.get('negated') and (negation.search(prefix) or STATEMENT_CONTEXT.search(prefix)):
                suppressed += 1
                continue
            start, end = original_span(text, mapping, match.start(), match.end())
            add(rule['id'], rule['kind'], rule['stage'], rule['label']['en'], rule['label']['ar'],
                rule['explanation']['en'], rule['explanation']['ar'], rule['severity'], start, end)
            count += 1

    phones = []
    for match in PHONES.finditer(masked):
        context = masked[max(0, match.start()-35):min(len(masked), match.end()+20)]
        if not (match.group().startswith(('+', '00')) or any(cue in context for cue in config['phone_cues'])):
            continue
        if len(phones) >= 5:
            break
        start, end = original_span(text, mapping, match.start(), match.end())
        phone = normalize_phone(match.group())
        phones.append({'phone': phone, 'start': start, 'end': end})
        add('phone_destination', 'destination', 'destination', 'Phone destination', 'وجهة هاتفية',
            'A phone destination was observed; ownership was not verified and no call was made.',
            'لوحظت وجهة هاتفية؛ لم تُتحقق ملكيتها ولم تُجرَ مكالمة.', start=start, end=end, origin='Local phone parsing')
    references, registry_status = reference_entities(rules_config())
    phone_reference_unavailable = 0
    for entity in references:
        aliases = set(entity['aliases']) | {entity['name']} | set(config['entity_aliases'].get(entity['name'], []))
        matches = []
        for alias in aliases:
            alias_normal, _ = normalize_with_spans(alias)
            matches.extend(re.finditer(r'(?<!\w)' + re.escape(alias_normal) + r'(?!\w)', masked, re.I))
        if not matches:
            continue
        match = min(matches, key=lambda m: m.start())
        start, end = original_span(text, mapping, match.start(), match.end())
        add('entity_mention', 'identity', 'identity', 'Named entity claim', 'ادعاء جهة مسمّاة',
            'A reference entity was mentioned; this does not verify sender identity.',
            'ذُكرت جهة موجودة في المراجع؛ لا يتحقق بذلك من هوية المرسل.', start=start, end=end, origin=entity['source'])
        for link in links:
            host = link['host']
            if not host:
                continue
            if not any(host == official or host.endswith('.'+official) for official in entity['official_domains']):
                add('unofficial_destination', 'destination', 'destination', 'Named entity and non-reference link', 'جهة مسمّاة ورابط خارج مراجعها',
                    'The named entity is paired with a host outside its listed official domains; federation or incomplete references can also explain this.',
                    'يرافق اسم الجهة مضيف خارج نطاقاتها الرسمية المدرجة؛ قد تفسر ذلك خدمات موحّدة أو مراجع ناقصة أيضًا.',
                    'use_caution', link['start'], link['end'], entity['source'])
        official_phones = entity.get('official_phones', [])
        if phones and not official_phones:
            phone_reference_unavailable += 1
        for phone in phones if official_phones else []:
            if phone['phone'] not in {normalize_phone(value) for value in official_phones}:
                add('unofficial_destination', 'destination', 'destination', 'Named entity and non-reference phone', 'جهة مسمّاة ورقم خارج مراجعها',
                    'The phone does not match this entity\'s supplied official phone references; the directory may be incomplete and ownership was not verified.',
                    'لا يطابق الرقم مراجع هواتف الجهة المقدّمة؛ قد يكون الدليل ناقصًا ولم تُتحقق الملكية.',
                    'use_caution', phone['start'], phone['end'], entity['source'])

    for url in qr_urls[:5]:
        checked = scan_link(url)
        data = checked['details']
        if not data.get('input_valid'):
            continue
        qr_links.append({'url': data['url'], 'host': data['host'], 'registered_domain': data['registered_domain'], 'threat_level': checked['threat_level']})
        add('qr_link', 'destination', 'destination', 'Decoded QR destination', 'وجهة QR مفكوكة',
            'A supplied decoded QR URL was analyzed locally; screenshot authenticity is unverified.',
            'حُلّل رابط QR المفكوك المقدّم محليًا؛ لم تُتحقق أصالة الصورة.', checked['threat_level'], origin='Local QR evidence')
        if checked['threat_level'] != 'no_warning':
            features.add('flagged_destination')
        features.add('destination_link')
    visible_domains = sorted({item['registered_domain'] for item in links if item['registered_domain']})
    qr_domains = sorted({item['registered_domain'] for item in qr_links if item['registered_domain']})
    comparison = 'not_present'
    if qr_links:
        comparison = 'no_visible_links' if not visible_domains else 'same_domain' if set(qr_domains).issubset(visible_domains) else 'different_domains'
        if qr_coverage_limited or (comparison == 'different_domains' and len(seen) > len(links)):
            comparison = 'limited_coverage'
            add('qr_comparison_incomplete', 'destination', 'destination', 'QR comparison incomplete', 'مقارنة QR غير مكتملة',
                'Some visible or decoded destinations were unreadable or omitted; a complete domain comparison is unavailable.',
                'تعذّرت قراءة بعض الوجهات الظاهرة أو المفكوكة أو أُغفلت؛ لا تتوفر مقارنة نطاقات كاملة.', 'use_caution', origin='Local URL/QR comparison')
        if comparison == 'different_domains':
            add('qr_domain_mismatch', 'destination', 'destination', 'QR and visible text lead to different domains', 'اختلاف نطاق QR عن النص',
                'Reviewed and decoded domains differ; legitimate redirects can also differ.',
                'تختلف النطاقات المراجعة عن المفكوكة؛ قد تختلف نطاقات التحويل المشروعة أيضًا.', 'use_caution', origin='Local URL/QR comparison')
    elif qr_coverage_limited:
        comparison = 'limited_coverage'
        add('qr_comparison_incomplete', 'destination', 'destination', 'QR comparison incomplete', 'مقارنة QR غير مكتملة',
            'QR decoding was incomplete; no complete comparison is available.', 'لم يكتمل فك QR؛ لا تتوفر مقارنة كاملة.', 'use_caution', origin='Local URL/QR comparison')

    for combo in config['combinations']:
        if set(combo['all']) <= features and (not combo.get('any') or set(combo['any']) & features):
            add(combo['id'], 'combination', combo['stage'], combo['label']['en'], combo['label']['ar'],
                combo['explanation']['en'], combo['explanation']['ar'], combo['severity'], origin='Configured contextual combination')
    status = 'ok'
    local_packs=evaluate_packs(text)
    if local_packs['status']!='ok':
        status='inconclusive'
        add('local_packs_unavailable','availability','destination','Local packs unavailable','الحزم المحلية غير متاحة',
            'Some local anti-fraud packs could not run.','تعذّر تشغيل بعض حزم مكافحة الاحتيال المحلية.','use_caution')
    for item in local_packs['signals']:
        evidence.append(item); indicators.append({**item,'detail':item['explanation']['en']})
    if len(evidence) > config['max_evidence']:
        status = 'inconclusive'
        evidence = evidence[:config['max_evidence']]
        add('coverage_limit', 'destination', 'destination', 'Evidence coverage limited', 'تغطية الأدلة محدودة',
            'The configured evidence budget was exceeded; further signals may be missing.',
            'تجاوزت الأدلة الحد المضبوط؛ قد تغيب مؤشرات إضافية.', 'use_caution')
    scan_progress('message_context_checked')
    stage_order = {stage: index for index, stage in enumerate(config['stages'])}
    evidence.sort(key=lambda item: (stage_order[item['stage']], item['start']))
    levels = {item['severity'] for item in indicators}
    level = 'potential_threat' if 'potential_threat' in levels else 'use_caution' if 'use_caution' in levels else 'no_warning'
    en, ar = {
        'potential_threat': ('The message contains potential-threat signals; verify independently before sharing secrets or paying.',
                             'تتضمن الرسالة مؤشرات تهديد محتمل؛ تحقّق بصورة مستقلة قبل مشاركة أسرار أو الدفع.'),
        'use_caution': ('Some observed wording or destinations warrant caution; this does not verify the sender or prove fraud.',
                        'تستدعي بعض العبارات أو الوجهات الملحوظة الحذر؛ لا يتحقق بذلك من المرسل أو يُثبت الاحتيال.'),
        'no_warning': ('No warning matched these limited rules; the sender\'s identity and safety were not verified.',
                       'لم تطابق هذه القواعد المحدودة تحذيرًا؛ لم تُتحقق هوية المرسل أو الأمان.'),
    }[level]
    if not indicators:
        indicators = [{'label': 'No matched warning signals', 'label_ar': 'لا توجد تحذيرات مطابقة', 'detail': en,
                       'severity': 'no_warning', 'explanation': {'en': en, 'ar': ar}, 'source': 'Local rule evaluation'}]
    result = build_response('message', ThreatLevel(level), en, details={
        'analysis_status': status, 'text_checked': bool(text.strip()), 'source': source,
        'evidence': evidence, 'links': links, 'phones': phones,
        'local_packs':{key:value for key,value in local_packs.items() if key!='signals'},
        'language': 'Arabic / mixed' if re.search(r'[\u0600-\u06ff]', text) else 'English / other',
        'links_found': len(seen), 'links_analyzed': len(links), 'external_apis_used': [],
        'analysis_method': 'Configured local language rules + offline URL analysis',
        'offset_units': 'unicode_codepoints_end_exclusive',
        'evidence_stages': config['stages'], 'suppressed_negated_matches': suppressed,
        'rules_sha256': hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest(),
        'registry_source': registry_status, 'phone_reference_unavailable': phone_reference_unavailable,
        'qr_comparison': {'status': comparison, 'visible_domains': visible_domains, 'qr_domains': qr_domains, 'qr_links': qr_links},
        'gemini': {'status': 'not_requested'},
        'limitations': ['Sender identity and screenshot authenticity were not verified.',
                        'Only visible text and up to five links are checked; destinations were not visited.',
                        'Rules are not a trained classifier; synthetic evaluation does not establish real-world accuracy.'],
    })
    result.update(summary_ar=ar, evidence=evidence or [{'signal': 'scope', 'explanation': {'en': en, 'ar': ar}, 'source': 'Local rule evaluation'}])
    result['indicators'] = indicators
    from core.attack_reasoning import reason_from_evidence
    result['details']['reasoning'] = reason_from_evidence(result['evidence'])
    return result

