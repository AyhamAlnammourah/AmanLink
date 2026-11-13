import unittest

from core.message_analyzer import analyze_message


class MessageAnalyzerTest(unittest.TestCase):
    def test_arabic_request_to_share_code_is_high_risk(self):
        text = 'ارسل رمز التحقق الآن لتحديث حسابك'
        result = analyze_message(text, 'whatsapp')
        self.assertEqual(result['threat_level'], 'potential_threat')
        self.assertTrue(any(item['kind'] == 'sensitive_request' for item in result['details']['evidence']))

    def test_legitimate_otp_warning_is_not_a_request_to_share(self):
        for text in ['Never share your verification code with anyone.', 'رمز التحقق الخاص بك هو 123456. لا تشارك رمز التحقق مع أي شخص.']:
            with self.subTest(text=text):
                result = analyze_message(text)
                self.assertEqual(result['threat_level'], 'no_warning')

    def test_evidence_offsets_refer_to_original_arabic_text(self):
        text = 'مرحبا 👋 عاجل ارسل رمز التحقق إلى موظف الدعم'
        result = analyze_message(text)
        for evidence in result['details']['evidence']:
            self.assertEqual(text[evidence['start']:evidence['end']], evidence['quote'])

    def test_bare_google_domain_does_not_invent_an_http_warning(self):
        result = analyze_message('Visit google.com for help.')
        self.assertEqual(result['threat_level'], 'no_warning')
        self.assertEqual(result['details']['links'][0]['host'], 'google.com')

    def test_payment_and_suspicious_destination_are_combined(self):
        result = analyze_message('ادفع رسوم التوصيل عبر https://google.attacker.example.org')
        self.assertEqual(result['threat_level'], 'potential_threat')
        self.assertTrue(any(item['label'] == 'Payment request with a flagged destination' for item in result['indicators']))

    def test_negative_payment_advice_is_not_a_payment_request(self):
        self.assertEqual(analyze_message('Do not pay any fee.')['threat_level'], 'no_warning')

    def test_email_address_is_not_extracted_as_a_web_destination(self):
        self.assertEqual(analyze_message('Contact person@example.com')['details']['links_analyzed'], 0)

    def test_longer_domain_is_not_truncated_at_com(self):
        result = analyze_message('ادفع رسوم عبر google.com.attacker.xyz')
        self.assertEqual(result['details']['links'][0]['host'], 'google.com.attacker.xyz')
        self.assertEqual(result['threat_level'], 'potential_threat')

    def test_maximum_five_destinations_are_analyzed_and_coverage_is_reported(self):
        result = analyze_message(' '.join(f'https://host{i}.example.com' for i in range(8)))
        self.assertEqual(result['details']['links_found'], 8)
        self.assertEqual(result['details']['links_analyzed'], 5)

    def test_qr_and_reviewed_text_domain_difference_is_explained_without_confirming_fraud(self):
        result = analyze_message('Visit https://visible.example.com', qr_urls=['https://destination.example.net/pay'])
        self.assertEqual(result['details']['qr_comparison']['status'], 'different_domains')
        self.assertEqual(result['details']['qr_comparison']['visible_domains'], ['example.com'])
        self.assertEqual(result['details']['qr_comparison']['qr_domains'], ['example.net'])
        self.assertEqual(result['threat_level'], 'use_caution')
        self.assertTrue(any('legitimate' in item['detail'] for item in result['indicators']))

    def test_same_registered_domain_does_not_create_a_difference_warning(self):
        result = analyze_message('Visit https://www.example.co.uk', qr_urls=['https://pay.example.co.uk/order'])
        self.assertEqual(result['details']['qr_comparison']['status'], 'same_domain')
        self.assertEqual(result['threat_level'], 'no_warning')

    def test_qr_without_readable_text_can_be_analyzed_and_reports_missing_comparison(self):
        result = analyze_message('', qr_urls=['https://example.com'])
        self.assertEqual(result['details']['qr_comparison']['status'], 'no_visible_links')
        self.assertEqual(result['details']['qr_comparison']['qr_links'][0]['host'], 'example.com')

    def test_invalid_qr_payload_is_not_treated_as_a_website(self):
        result = analyze_message('Ordinary text.', qr_urls=['WIFI:T:WPA;S:Sample;P:secret;;'])
        self.assertEqual(result['details']['qr_comparison']['status'], 'not_present')

    def test_unchecked_visible_links_do_not_create_a_false_qr_domain_mismatch(self):
        text = ' '.join(f'https://site{i}.example.com' for i in range(5)) + ' https://destination.example.net'
        result = analyze_message(text, qr_urls=['https://destination.example.net/pay'])
        self.assertEqual(result['details']['qr_comparison']['status'], 'limited_coverage')
        self.assertFalse(any(item['label'] == 'QR and visible text lead to different domains' for item in result['indicators']))


if __name__ == '__main__':
    unittest.main()
