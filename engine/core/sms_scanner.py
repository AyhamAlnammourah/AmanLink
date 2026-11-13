"""SMS uses the same contextual Arabic/English evidence rules as Message Lab."""
from core.message_analyzer import analyze_message


def scan_sms(message: str) -> dict:
    result = analyze_message(message or '', source='sms')
    result['scan_type'] = 'sms'
    result['details']['message_length'] = len(message or '')
    result['details']['flagged_keywords'] = list(dict.fromkeys(
        item['quote'] for item in result['details']['evidence']
        if item['severity'] != 'no_warning'
    ))[:30]
    return result
