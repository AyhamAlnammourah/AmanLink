import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from core.local_fraud import evaluate_packs
from core.vishing import analyze_call
from core.message_analyzer import analyze_message

class LocalPacksTest(unittest.TestCase):
    def test_each_pack_arabic_english_warning_and_benign(self):
        examples={
            'parcel':('البريد: ادفع رسوم الطرد الان','Parcel: pay shipping fees now','البريد: تم تسليم الطرد','Parcel tracking status was updated'),
            'bank_wallet':('المحفظة: ارسل رمز التحقق','Bank: tell me your password','البنك: كشف الحساب متاح في التطبيق','Bank statement available in the known app'),
            'telecom':('شركة الاتصالات: ارسل رمز التحقق','Telecom: share your OTP','الاتصالات: تم تحديث معلومات الفرع','Telecom store opening hours changed'),
            'government':('وزارة: ادفع رسوم المعاملة','Government: share your password','وزارة: التعليمات متاحة على الموقع','Government office opening hours'),
            'prizes':('ربحت جائزة: ادفع لاستلامها','You won a prize: pay to claim','الجائزة للمتسابق الفائز','The prize was awarded at yesterday’s event'),
            'jobs':('فرصة عمل: ادفع رسوم التوظيف','Job offer: pay an advance fee','فرصة عمل: المقابلة غدا في المكتب','Job interview scheduled for tomorrow'),
        }
        for pack,items in examples.items():
            for text in items[:2]:
                with self.subTest(pack=pack,language=text):
                    result=evaluate_packs(text)
                    signals=[s for s in result['signals'] if s['pack']==pack]
                    self.assertTrue(signals);self.assertTrue(all(s['explanation']['ar'] and s['explanation']['en'] for s in signals))
                    self.assertTrue(all(text[s['start']:s['end']]==s['quote'] for s in signals))
            for text in items[2:]: self.assertFalse(evaluate_packs(text)['signals'],(pack,text))
    def test_negated_advice_is_not_a_secret_request(self):
        for text in ['Bank: never share your password','Bank: do not send your OTP','البنك: لا ترسل رمز التحقق','Bank: we will send your OTP','Job: we will pay your wages']:
            self.assertFalse(evaluate_packs(text)['signals'])
    def test_missing_pack_is_inconclusive(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual('inconclusive',evaluate_packs('bank',Path(directory))['status'])
    def test_same_message_result_carries_local_sector_context(self):
        result=analyze_message('Bank: share your OTP')
        self.assertEqual('potential_threat',result['threat_level'])
        self.assertIn('bank',result['details']['local_packs']['sectors'])
        self.assertTrue(any(s['signal'].startswith('local_bank_wallet') for s in result['evidence']))

class VishingTest(unittest.TestCase):
    def test_each_secret_or_remote_access_is_a_high_risk_observed_request(self):
        for action in ('otp','cvv','password','card_data','remote_access'):
            result=analyze_call('bank',[action],'none')
            self.assertEqual('potential_threat',result['threat_level'])
            self.assertTrue(result['evidence'][0]['explanation']['ar'])
            self.assertEqual([],result['details']['external_apis_used'])
    def test_pressure_and_unknown_answers_and_no_warning(self):
        self.assertEqual('use_caution',analyze_call('telecom',['fee'],'urgent')['threat_level'])
        self.assertEqual('no_warning',analyze_call('other',['none'],'none')['threat_level'])
        self.assertEqual('inconclusive',analyze_call('unknown',['unknown'],'unknown')['details']['analysis_status'])
        self.assertTrue(any(e['signal']=='reported_money_loss' for e in analyze_call('bank',['none'],'none',True)['evidence']))
    def test_missing_call_rules_is_unavailable_not_clean(self):
        with patch('core.vishing.Path.read_text',side_effect=OSError):
            self.assertEqual('inconclusive',analyze_call('bank',['otp'],'urgent')['details']['analysis_status'])
