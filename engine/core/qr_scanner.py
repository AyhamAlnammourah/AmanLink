"""Inspect every bounded unique decoded payload without executing its actions."""
from core.qr_decode import decode_image
from core.qr_payload import analyze_qr_payload, qr_response


async def check_qr_reputation(result, providers, timeout=18):
    """Bound consented reputation work independently of native decoding; no direct visit."""
    import asyncio
    from core.link_scanner import scan_link
    jobs, checked, checks = [], set(), []
    codes = result['details'].get('codes', [result])
    candidates = [(index, code) for index, code in enumerate(codes, 1)
                  if code['details'].get('qr_type') == 'URL' and code['details'].get('reputation_allowed')
                  and code['details'].get('full_url')]
    async def lookup(index, source, callback, url):
        try:
            findings = await asyncio.wait_for(callback(url), timeout=timeout)
        except Exception:
            findings = []  # Failure becomes explicit unavailable evidence below, never a clean result.
        coverage = getattr(findings, 'coverage', None)
        if isinstance(coverage, dict):
            status = coverage.get('status', 'unavailable')
            completed = status == 'reported' and coverage.get('completed') is True and bool(findings)
            attempted = coverage.get('attempted') is True
        else:
            completed = bool(findings) and not any(any(word in item.label.lower() for word in
                ('error', 'not configured', 'pending', 'no analysis', 'unavailable')) for item in findings)
            status = 'reported' if completed else 'unavailable'
            attempted = True
        unavailable = not completed
        if not completed and status == 'reported':
            status = 'unavailable'
        checks.append({'code_index': index, 'source': source, 'status': status,
                       'attempted': attempted, 'completed': completed})
        if unavailable:
            evidence = [{'signal': 'reputation_unavailable', 'label': source + ': unavailable',
                'label_ar': source + ': غير متاح', 'severity': 'use_caution', 'source': source,
                'explanation': {'en': 'This external check did not complete; no safety finding is available.',
                    'ar': 'لم يكتمل هذا الفحص الخارجي؛ لا يتوفر استنتاج بشأن الأمان.'}}]
        else:
            evidence = [{'signal': 'reputation_report', 'label': item.label, 'label_ar': source,
                'severity': item.severity.value, 'source': source, 'explanation': {'en': item.detail,
                    'ar': ('أبلغ المزود عن مؤشر خطر؛ هذا إرشاد وليس ضمانًا.' if item.severity.value == 'potential_threat'
                        else 'نتيجة أبلغ عنها المزود؛ عدم التحذير لا يضمن سلامة الرابط.' if item.severity.value == 'no_warning'
                        else 'أبلغ المزود عن نتيجة تستدعي الحذر؛ لا تثبت وحدها وجود ضرر.')}} for item in findings]
        return index, evidence, unavailable
    for index, code in candidates:
        url = code['details']['full_url']
        if url in checked: continue
        checked.add(url)
        if len(checked) > 5: break
        local = scan_link(url)['details']
        if not local.get('input_valid'): continue
        for source, callback in providers.items(): jobs.append(lookup(index, source, callback, local['url']))
    for index, evidence, unavailable in await asyncio.gather(*jobs):
        code = codes[index-1]
        code['evidence'].extend(evidence)
        if unavailable: code['details']['analysis_status'] = 'inconclusive'
        code.update(qr_response(code['evidence'], code['details']))
        result['evidence'].extend({**item, 'code_index': index} for item in evidence)
        if unavailable: result['details']['analysis_status'] = 'inconclusive'
    result['details'].update(reputation_checks=checks,
        external_apis_used=sorted({item['source'] for item in checks if item['completed']}),
        reputation_coverage_limited=len(checked) > 5)
    result.update(qr_response(result['evidence'], result['details']))
    return result


def scan_qr(image_bytes: bytes) -> dict:
    return report_decoded_qr(decode_image(image_bytes))


def report_decoded_qr(decoded: dict) -> dict:
    payloads = decoded['payloads']
    codes, evidence = [], []
    for index, payload in enumerate(payloads, 1):
        result = analyze_qr_payload(payload['text'], len(payloads))
        result['details'].update(code_index=index, decoders=payload.get('decoders', []))
        codes.append(result)
        evidence.extend({**item, 'code_index': index} for item in result['evidence'])
    details = dict(codes[0]['details']) if codes else {'qr_type': 'UNKNOWN'}
    partial = decoded['status'] != 'ok' or any(code['details']['analysis_status'] != 'ok' for code in codes)
    details.update(codes=codes, total_codes_found=len(codes), unique_payload_count=len(codes),
        detected_regions=decoded.get('detected_regions', 0), decoder_status=decoded.get('decoders', {}),
        metadata_stripped=decoded.get('metadata_stripped', False), decode_issues=decoded.get('issues', []),
        decode_reason=decoded.get('reason'), analysis_status='inconclusive' if partial else 'ok',
        external_apis_used=[], actions_performed=False)
    if len(codes) > 1: details['qr_type'] = 'MULTIPLE'
    if partial or not codes:
        en, ar = 'Some QR decoding was unavailable, unreadable or limited; absence of a decoded result is not a safety finding.', 'تعذّر بعض فك QR أو قراءته أو حُدّ ضمن القيود؛ غياب نتيجة مفكوكة ليس دليل أمان.'
        evidence.append({'signal': 'decode_incomplete', 'label': 'QR decoding incomplete', 'label_ar': 'فك QR غير مكتمل',
            'explanation': {'en': en, 'ar': ar}, 'source': 'Bounded QR decoder', 'severity': 'use_caution'})
    return qr_response(evidence, details)
