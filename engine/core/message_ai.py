"""Merge a consented optional opinion without replacing local evidence."""
import re


def merge_gemini(result, text, indicators):
    result['details']['local_verdict'] = result['threat_level']
    status = 'ok' if indicators and all(getattr(item, 'availability', 'ok') == 'ok' for item in indicators) else 'inconclusive'
    attempted = any(getattr(item, 'attempted', True) for item in indicators)
    result['details']['gemini'] = {'status': status, 'attempted': attempted, 'checked_characters': min(len(text), 2000) if attempted else 0}
    result['details']['external_apis_used'] = ['gemini'] if attempted else []
    for indicator in indicators:
        item = indicator.model_dump(mode='json')
        item.setdefault('explanation', {'en': item['detail'], 'ar': 'رأي خارجي اختياري؛ لا يتحقق من هوية المرسل.'})
        item.setdefault('label_ar', 'رأي خارجي اختياري')
        item.setdefault('source', 'Optional Gemini opinion')
        result['indicators'].append(item)
        for quote in indicator.flagged_keywords:
            if quote not in text[:2000]: continue
            for match in list(re.finditer(re.escape(quote), text[:2000]))[:4]:
                result['details']['evidence'].append({'signal': 'optional_ai_quote', 'kind': 'ai_opinion',
                    'stage': 'action', 'quote': match.group(), 'start': match.start(), 'end': match.end(),
                    'label': item['label'], 'label_ar': item['label_ar'], 'explanation': item['explanation'],
                    'severity': item['severity'], 'source': item['source'], 'origin': item['source']})
    order = {'identity': 0, 'pressure': 1, 'action': 2, 'destination': 3}
    result['details']['evidence'].sort(key=lambda item: (order.get(item.get('stage'), 2), item['start']))
    if result['details']['evidence']:
        advisories = [item for item in result.get('evidence', []) if item.get('signal') == 'apg_message_advisory']
        result['evidence'] = result['details']['evidence'] + advisories
    levels = {item['severity'] for item in result['indicators']}
    result['threat_level'] = 'potential_threat' if 'potential_threat' in levels else 'use_caution' if 'use_caution' in levels else 'no_warning'
    result['summary'] = 'Review the local evidence and optional external opinion; neither verifies the sender or guarantees safety.'
    result['summary_ar'] = 'راجع الأدلة المحلية والرأي الخارجي الاختياري؛ لا يتحقق أيٌّ منهما من المرسل أو يضمن الأمان.'
    result['details']['flagged_keywords'] = list(dict.fromkeys(
        item['quote'] for item in result['details']['evidence'] if item['quote'] and item['severity'] != 'no_warning'))[:30]
    return result
