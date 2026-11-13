"""Reusable breach orchestration; account identity is never part of returned data."""
import re
from core.models import build_response, ThreatLevel
from external.hibp import check_hibp, SOURCE


async def scan_breach(email: str, user_consent: bool = False):
    email = email.strip()
    valid = len(email) <= 255 and bool(re.fullmatch(r"[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}", email))
    lookup = await check_hibp(email, user_consent is True) if valid else {
        'status': 'inconclusive', 'reason': 'invalid_email', 'count': None, 'breaches': [], 'checked_externally': False}
    status = lookup['status']
    level = 'no_warning' if status == 'not_found' else 'potential_threat' if status == 'found' else 'use_caution'
    texts = {
        'found': ('HIBP returned account exposure records; review the affected services and secure your accounts.',
                  'أعاد HIBP سجلات تعرض للحساب؛ راجع الخدمات المتأثرة وعزّز أمان حساباتك.'),
        'not_found': ('No matching account exposure records were returned by HIBP; this does not guarantee safety.',
                      'لم يُعد HIBP سجلات تعرض مطابقة للحساب؛ لا يضمن ذلك الأمان.'),
        'inconclusive': ('The breach check is inconclusive; no absence of exposure can be established.',
                         'فحص التسريبات غير حاسم؛ لا يمكن إثبات عدم التعرض.')}
    en, ar = texts[status]
    evidence = [{'signal': 'hibp_' + status, 'explanation': {'en': en, 'ar': ar}, 'source': SOURCE}]
    result = build_response('breach', ThreatLevel(level), en, details={
        'lookup_status': status, 'lookup_reason': lookup.get('reason'), 'breach_count': lookup['count'],
        'breaches': lookup['breaches'], 'retry_after_seconds': lookup.get('retry_after_seconds'),
        'checked_externally': lookup['checked_externally'], 'validated': valid,
        'external_apis_used': ['hibp'] if lookup['checked_externally'] else []})
    result.update(summary_ar=ar, lookup_status=status, evidence=evidence)
    result['indicators'] = [{'label': 'HIBP account lookup', 'detail': en, 'severity': level,
                             'explanation': {'en': en, 'ar': ar}, 'source': SOURCE}]
    return result
