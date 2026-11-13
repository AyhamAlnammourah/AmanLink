"""Domain registration context from authoritative RDAP, with restricted ccTLD WHOIS fallback."""
from datetime import datetime, timezone

from core.models import Indicator, ThreatLevel, build_response
from core.registration_lookup import LookupUnavailable, RegistrationLookup, normalize_domain, parse_date

_lookup = RegistrationLookup()


def _evidence(signal, label, label_ar, explanation, explanation_ar, source, strength='neutral'):
    return {
        'signal': signal, 'label': label, 'label_ar': label_ar,
        'explanation': {'en': explanation, 'ar': explanation_ar},
        'source': source, 'strength': strength,
    }


def _response(status, summary, summary_ar, details, evidence):
    # Availability is separate from the existing three-value risk vocabulary.
    indicators = [
        Indicator(label=item['label'], detail=item['explanation']['en'], severity=ThreatLevel.NO_WARNING).model_dump(mode='json')
        for item in evidence
    ]
    for indicator, item in zip(indicators, evidence):
        indicator.update(label_ar=item['label_ar'], detail_ar=item['explanation']['ar'],
                         source=item['source'], signal=item['signal'])
    result = build_response('domain', ThreatLevel.NO_WARNING if status == 'ok' else ThreatLevel.USE_CAUTION,
                            summary, details=details)
    result.update(indicators=indicators, evidence=evidence, lookup_status=status, summary_ar=summary_ar)
    result['details'].update(lookup_status=status, verdict_available=False,
                             analysis_scope='Registration metadata only; no phishing or safety verdict.',
                             registration_signals=evidence)
    return result


def scan_domain(domain: str) -> dict:
    try:
        host, registered = normalize_domain(domain)
    except (ValueError, UnicodeError):
        return _response('inconclusive', 'Enter a valid public domain name.',
                         'أدخل اسم نطاق عام صالحًا.', {'lookup_reason': 'invalid_domain'}, [])
    try:
        metadata = _lookup.lookup(registered)
    except LookupUnavailable as error:
        return _response(
            'inconclusive',
            'Registration lookup is inconclusive. No domain safety conclusion is available.',
            'نتيجة استعلام التسجيل غير حاسمة. لا يتوفر استنتاج بشأن أمان النطاق.',
            {'host': host, 'registered_domain': registered, 'lookup_reason': error.reason,
             'retry_after_seconds': error.retry_after}, [])
    except Exception:
        # Parser/dependency failures must not expose exception text or become a clean result.
        return _response('inconclusive', 'Registration data could not be interpreted.',
                         'تعذّر تفسير بيانات تسجيل النطاق.',
                         {'host': host, 'registered_domain': registered, 'lookup_reason': 'invalid_response'}, [])

    now = datetime.now(timezone.utc)
    creation = parse_date(metadata.get('creation_date'))
    expiration = parse_date(metadata.get('expiration_date'))
    age = (now - creation).days if creation and creation <= now else None
    days_left = (expiration - now).days if expiration else None
    source = metadata['source']
    evidence = [_evidence(
        'registration_record', 'Registration record retrieved', 'تم استرجاع سجل التسجيل',
        'Public registration data was retrieved. Registration data does not prove ownership, legitimacy, or safety.',
        'تم استرجاع بيانات التسجيل العامة. لا تثبت هذه البيانات الملكية أو الموثوقية أو الأمان.', source)]
    if age is not None and age < 90:
        under_30 = age < 30
        evidence.append(_evidence(
            'newly_registered_30d' if under_30 else 'newly_registered_90d',
            'Registered less than 30 days ago' if under_30 else 'Registered less than 90 days ago',
            'مسجّل منذ أقل من 30 يومًا' if under_30 else 'مسجّل منذ أقل من 90 يومًا',
            f'Registration age is {age} days. Age is a weak context signal and cannot establish maliciousness.',
            f'عمر التسجيل {age} يومًا. العمر مؤشر سياقي ضعيف ولا يثبت وجود ضرر.', source, 'weak'))
    if age is None:
        evidence.append(_evidence(
            'age_unavailable', 'Registration age unavailable', 'عمر التسجيل غير متاح',
            'The registration date is missing, invalid, or in the future. Age was not inferred.',
            'تاريخ التسجيل مفقود أو غير صالح أو يقع في المستقبل. لم يُفترض عمر للنطاق.', source))
    if days_left is not None and days_left <= 30:
        evidence.append(_evidence(
            'expired' if days_left < 0 else 'expiring_soon',
            'Registration expiration has passed' if days_left < 0 else 'Registration expires within 30 days',
            'انقضى تاريخ انتهاء التسجيل' if days_left < 0 else 'ينتهي التسجيل خلال 30 يومًا',
            'The reported expiry is operational context, not a phishing finding or a guaranteed deletion date.',
            'تاريخ الانتهاء المبلّغ عنه معلومة تشغيلية، وليس دليل تصيد أو موعد حذف مضمونًا.', source, 'informational'))
    if metadata.get('redacted'):
        evidence.append(_evidence(
            'redacted_registration', 'Registration fields redacted or private', 'بيانات التسجيل محجوبة أو خاصة',
            'Redaction and registration privacy are neutral and are not evidence of maliciousness.',
            'حجب بيانات التسجيل والخصوصية أمران محايدان، ولا يشكّلان دليلًا على الضرر.', source))
    details = {**metadata, 'host': host, 'age_days': age, 'days_until_expiration': days_left,
               'external_apis_used': [metadata['lookup_method']]}
    return _response(
        'ok',
        'Registration data retrieved. Domain age and privacy do not establish whether a domain is safe or malicious.',
        'تم استرجاع بيانات التسجيل. لا يحدّد عمر النطاق أو خصوصيته ما إذا كان آمنًا أو ضارًا.',
        details, evidence)

