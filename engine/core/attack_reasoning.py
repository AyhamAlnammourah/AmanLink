"""Bounded stage reasoning from supplied observations, without changing verdicts."""
STAGES = {
    'identity': ('An identity claim can lead to a request for trust.', 'قد يتبع ادعاء الهوية طلب لكسب الثقة.',
                 'Verify identity using a known official channel.', 'تحقّق من الهوية عبر قناة رسمية معروفة.'),
    'pressure': ('Pressure may be followed by a request to act quickly.', 'قد يتبع الضغط طلب للتصرف بسرعة.',
                 'Pause and verify the request independently.', 'توقّف وتحقّق من الطلب بصورة مستقلة.'),
    'action': ('A sensitive request may lead to attempted information collection.', 'قد يؤدي الطلب الحساس إلى محاولة جمع معلومات.',
               'Keep passwords and verification codes private.', 'احتفظ بكلمات المرور ورموز التحقق لنفسك.'),
    'destination': ('An unexpected destination may receive submitted information.', 'قد تتلقى وجهة غير متوقعة المعلومات المرسلة.',
                    'Verify the destination before submitting sensitive information.', 'تحقّق من الوجهة قبل إرسال معلومات حساسة.'),
}


def reason_from_evidence(evidence):
    observed = []
    possible = []
    seen = set()
    for item in evidence[:200]:
        signal = item.get('signal') or item.get('id')
        stage = item.get('stage')
        if stage not in STAGES or not isinstance(signal, str) or not 0 < len(signal) <= 100:
            continue
        observed.append({'stage': stage, 'signal': signal, 'status': 'observed_indicator'})
        if stage in seen or item.get('severity') == 'no_warning':
            continue
        seen.add(stage)
        en, ar, advice_en, advice_ar = STAGES[stage]
        possible.append({'stage': stage, 'status': 'hypothetical', 'basis_signals': [signal],
                         'explanation': {'en': en, 'ar': ar}, 'advice': {'en': advice_en, 'ar': advice_ar}})
    return {'version': 'stage_rules_v1', 'observed': observed, 'possible_next_steps': possible}
