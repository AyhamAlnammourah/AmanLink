"""Synthetic bilingual rule, span, privacy and Evaluation Lab regressions."""
import copy
import json
import csv
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch, AsyncMock

import httpx
from config import provider_overrides
from core.message_analyzer import analyze_message, config_rules, _read_rules
from core.message_normalization import normalize_with_spans, normalize_phone
from core.link_identity import entity_context
from core.evaluation import evaluate_bundled_messages
from external.gemini_messages import check_gemini_sms


class ArabicMessageRulesTest(unittest.TestCase):
    def signals(self, result):
        return {item['signal'] for item in result['details']['evidence']}

    def test_arabic_normalization_preserves_exact_original_spans(self):
        text = '👋 أَنَا مِن البَـنْك؛ ابعــتلي رَمْزَ التَّحَقُّق خلال ٥ دقائق.'
        result = analyze_message(text)
        self.assertEqual('potential_threat', result['threat_level'])
        self.assertIn('sensitive_request', self.signals(result))
        normalized, _ = normalize_with_spans('أإآٱ ـ ٠١٢٣٤٥٦٧٨٩ ۰۱۲۳۴۵۶۷۸۹')
        self.assertEqual('اااا  0123456789 0123456789', normalized)
        for item in result['details']['evidence']:
            if item['start'] >= 0:
                self.assertEqual(item['quote'], text[item['start']:item['end']])
            self.assertTrue(item['explanation']['ar'])
            self.assertTrue(item['explanation']['en'])
            self.assertTrue(item['source'])

    def test_jordanian_secrets_and_bilingual_scenarios(self):
        for text in ['هسا ابعتلي OTP', 'بدنا منك كلمة السر', 'لازم تعطيني CVV البطاقة',
                     'Send your password now', 'Reply with your CVV', 'ابعت رمز التحقق']:
            with self.subTest(text=text):
                self.assertEqual('potential_threat', analyze_message(text)['threat_level'])
        for text, signal in [('شركة الاتصالات: خطك رح يتسكر', 'account_suspension'),
            ('Government tax office message', 'government_claim'), ('Your bank support team', 'bank_claim'),
            ('عرض عمل من البيت', 'job_offer'), ('You have won a prize', 'reward'),
            ('طردك يحتاج رسوم تخليص', 'parcel_fee'), ('Pay via this link https://example.com', 'payment_link')]:
            with self.subTest(text=text): self.assertIn(signal, self.signals(analyze_message(text)))

    def test_negation_has_clause_scope_and_does_not_suppress_later_attack(self):
        for text in ['أوعى تبعت رمز التحقق لأي حدا.', 'لا تشارك كلمة المرور.', 'Do not send your OTP.',
                     'Never share your CVV.', 'Do not pay any fee.']:
            self.assertEqual('no_warning', analyze_message(text)['threat_level'])
        self.assertEqual('potential_threat', analyze_message('Never share your code. Send your OTP to this agent now.')['threat_level'])

    def test_evidence_sequence_is_stage_order_not_text_order(self):
        text = 'ادفع رسوم التوصيل عبر https://example.org/pay هسا؛ أنا من البنك.'
        evidence = analyze_message(text)['details']['evidence']
        stages = [item['stage'] for item in evidence]
        rank = {'identity': 0, 'pressure': 1, 'action': 2, 'destination': 3}
        self.assertEqual(sorted(stages, key=rank.get), stages)
        self.assertEqual('identity', stages[0])
        self.assertEqual('destination', stages[-1])

    def test_entity_phone_comparison_only_when_references_exist(self):
        entity = {'name': 'Test Carrier', 'aliases': ['تيست كاريير'], 'official_domains': ['carrier.example.com'],
            'official_phones': ['+12025550100'], 'verified_at': '2026-11-12'}
        token = entity_context.set({'status': 'available', 'entities': [entity]})
        try:
            result = analyze_message('تيست كاريير: اتصل على +12025550101 هسا')
            self.assertIn('unofficial_destination', self.signals(result))
            result = analyze_message('تيست كاريير: اتصل على +12025550100')
            self.assertNotIn('unofficial_destination', self.signals(result))
            result = analyze_message('تيست كاريير: https://other.example.net/pay')
            self.assertIn('unofficial_destination', self.signals(result))
            result = analyze_message('تيست كاريير: https://carrier.example.com/help')
            self.assertNotIn('unofficial_destination', self.signals(result))
        finally: entity_context.reset(token)
        result = analyze_message('Google support: call +12025550101')
        self.assertNotIn('unofficial_destination', self.signals(result))
        self.assertEqual(1, result['details']['phone_reference_unavailable'])
        self.assertEqual('+962790000000', normalize_phone('٠٧٩٠٠٠٠٠٠٠'))

    def test_json_rules_reload_without_code_change_and_invalid_rules_are_inconclusive(self):
        original = copy.deepcopy(config_rules())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'rules.json'
            path.write_text(json.dumps(original), encoding='utf-8')
            with patch('core.message_analyzer.RULES_PATH', path):
                first = analyze_message('syntheticnewtoken')
                self.assertEqual('no_warning', first['threat_level'])
                changed = copy.deepcopy(original)
                changed['rules'][4]['pattern'] = 'syntheticnewtoken|anotherunusedtoken'
                path.write_text(json.dumps(changed), encoding='utf-8')
                self.assertEqual('use_caution', analyze_message('syntheticnewtoken')['threat_level'])
                path.write_text('{invalid json', encoding='utf-8')
                self.assertEqual('inconclusive', analyze_message('ordinary text')['details']['analysis_status'])
        _read_rules.cache_clear()

    def test_rule_fingerprint_refreshes_after_configuration_update(self):
        from core.provenance import rules_digest
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'message_rules.json'
            path.write_text('{"version":1}', encoding='utf-8')
            with patch('core.provenance._rule_paths', return_value=(root, [path])):
                before = rules_digest()
                path.write_text('{"version":200}', encoding='utf-8')
                self.assertNotEqual(before, rules_digest())

    def test_bundled_dataset_balanced_evaluated_offline_and_does_not_export_text(self):
        path = Path(__file__).parent / 'data' / 'messages_synthetic.json'
        samples = json.loads(path.read_text(encoding='utf-8'))
        with path.with_suffix('.csv').open(encoding='utf-8', newline='') as stream:
            self.assertEqual(samples, list(csv.DictReader(stream)))
        self.assertEqual(120, len(samples))
        self.assertEqual({'phishing': 60, 'benign': 60}, dict(Counter(row['label'] for row in samples)))
        for lang in ('ar', 'en'):
            group = [row for row in samples if row['id'].startswith(lang+'_')]
            self.assertEqual(60, len(group))
            self.assertEqual({'phishing': 30, 'benign': 30}, dict(Counter(row['label'] for row in group)))
        with patch('socket.getaddrinfo', side_effect=AssertionError('No external checks')):
            report = evaluate_bundled_messages()
        self.assertEqual(120, report['sample_count'])
        for variant in report['variants'].values():
            for group, size in [('all', 120), ('arabic', 60), ('english', 60)]:
                self.assertEqual(size, variant['metrics'][group]['count'])
                for policy in ('red_only', 'red_or_yellow'):
                    metrics = variant['metrics'][group][policy]
                    self.assertEqual(size, sum(metrics[key] for key in ('tp', 'fp', 'fn', 'tn')))
        self.assertNotIn(samples[0]['text'], json.dumps(report, ensure_ascii=False))
        self.assertEqual([], report['external_apis_used'])


class OptionalGeminiMessageTest(unittest.IsolatedAsyncioTestCase):
    async def test_integration_and_both_endpoints_require_explicit_consent(self):
        import main
        with patch('external.gemini_messages.httpx.AsyncClient') as client:
            result = await check_gemini_sms('sensitive text', False)
            client.assert_not_called()
            self.assertEqual('inconclusive', result[0].availability)
        with patch('main.check_gemini_sms', AsyncMock()) as provider:
            await main.scan_sms_endpoint(main.SMSRequest(message='ordinary message'))
            await main.scan_message_endpoint(main.MessageRequest(text='ordinary message'))
            provider.assert_not_awaited()

    async def test_invalid_schema_unsupported_quotes_and_identity_claims_not_trusted(self):
        token = provider_overrides.set({'gemini_api_key': 'synthetic-only'})
        client = AsyncMock()
        client.__aenter__.return_value = client
        base = {'is_phishing': True, 'confidence': 'high', 'techniques': [],
            'flagged_keywords': ['invented'], 'explanation': {'en': 'Untrusted opinion', 'ar': 'رأي غير موثّق'}}
        try:
            for value in (base, {**base, 'is_phishing': 'true'}, {**base, 'flagged_keywords': 'OTP'},
                          {**base, 'explanation': {'en': 'missing Arabic'}}):
                client.post.return_value = httpx.Response(200, request=httpx.Request('POST', 'https://example.test'),
                    json={'candidates': [{'content': {'parts': [{'text': json.dumps(value)}]}}]})
                with patch('external.gemini_messages.httpx.AsyncClient', return_value=client):
                    items = await check_gemini_sms('Send OTP', True)
                self.assertEqual('inconclusive', items[0].availability)
                self.assertEqual([], items[0].flagged_keywords)
        finally: provider_overrides.reset(token)
