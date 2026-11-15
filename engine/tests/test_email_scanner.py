"""Synthetic reserved-domain fixtures; no actual email or external services."""
import io
import json
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

import dns.exception
import dns.resolver
from fastapi import UploadFile
from core.email_auth import aligned, parse_results
from core.email_dns import lookup_policy
from core.email_scanner import scan_email
from core.link_scanner import scan_link

FIXTURES = Path(__file__).parent / 'fixtures'


class EmailScannerTest(unittest.TestCase):
    def fixture(self, name):
        return (FIXTURES / ('email_' + name + '.eml')).read_bytes()

    def test_pass_fixture_extracts_headers_alignment_and_local_link(self):
        with patch('core.email_scanner.lookup_policy') as dns_lookup:
            result = scan_email(self.fixture('pass'))
        dns_lookup.assert_not_called()
        self.assertEqual('no_warning', result['threat_level'])
        details = result['details']
        self.assertEqual('notice@mail.example.com', details['sender']['address'])
        self.assertEqual('help@example.com', details['reply_to_mailbox']['address'])
        self.assertEqual('bounce@mail.example.com', details['return_path_mailbox']['address'])
        self.assertEqual('<synthetic-pass@example.com>', details['message_id'])
        self.assertEqual(2, len(details['received_chain']))
        self.assertIn('outbound.example.com', details['received_chain'][0])
        self.assertEqual(['mail.example.com'], details['dkim_signing_domains'])
        auth = details['authentication_results'][0]
        self.assertTrue(auth['aligned_pass_relaxed'])
        self.assertTrue(auth['aligned_pass_strict'])  # DKIM aligns exactly.
        self.assertFalse(auth['trusted'])
        assessment = details['authentication_assessment']
        self.assertEqual('present_untrusted', assessment['header_claims']['status'])
        self.assertIn('not authenticated', assessment['header_claims']['explanation']['en'])
        self.assertIn('لم نثبت صدورها', assessment['header_claims']['explanation']['ar'])
        self.assertEqual('not_performed', assessment['cryptographic_verification']['status'])
        self.assertIn('not performed', assessment['cryptographic_verification']['explanation']['en'])
        self.assertEqual('not_requested', details['dns']['spf']['status'])
        self.assertEqual(1, len(details['links']))
        for item in result['evidence']:
            self.assertTrue(item['explanation']['ar'])
            self.assertTrue(item['explanation']['en'])
            self.assertIn(item['basis'], ('local_analysis', 'header_claim'))
            self.assertTrue(item['source'])

    def test_spf_pass_for_unaligned_domain_is_not_dmarc_pass(self):
        result = scan_email(self.fixture('fail'))
        self.assertEqual('use_caution', result['threat_level'])
        auth = result['details']['authentication_results'][0]
        self.assertFalse(auth['aligned_pass_relaxed'])
        self.assertFalse(auth['aligned_pass_strict'])

    def test_spoofed_fixture_combines_actual_name_mismatch_and_reported_fail(self):
        result = scan_email(self.fixture('spoofed'))
        self.assertEqual('potential_threat', result['threat_level'])
        self.assertIn('display_name_spoofing', [item['signal'] for item in result['evidence']])
        self.assertIn('reply_to_mismatch', [item['signal'] for item in result['evidence']])
        self.assertEqual('https://example.org/account', result['details']['links'][0]['url'])

    def test_alignment_public_suffix_boundaries_idna_and_strict(self):
        self.assertTrue(aligned('mail.example.co.uk', 'example.co.uk'))
        self.assertFalse(aligned('mail.example.co.uk', 'example.co.uk', 'strict'))
        self.assertFalse(aligned('example.co.uk', 'evil.co.uk'))
        self.assertFalse(aligned('example.com.evil.org', 'example.com'))
        self.assertTrue(aligned('Bücher.de', 'xn--bcher-kva.de'))
        self.assertIsNone(aligned(None, 'example.com'))

    def test_missing_headers_do_not_invent_authentication_or_dns_policy(self):
        result = scan_email(b'From: user@example.com\r\n\r\nHello')
        self.assertEqual('inconclusive', result['lookup_status'])
        self.assertEqual([], result['details']['authentication_results'])
        self.assertEqual('absent', result['details']['authentication_assessment']['header_claims']['status'])
        self.assertEqual('not_performed', result['details']['authentication_assessment']['cryptographic_verification']['status'])
        self.assertNotIn('DMARC: Not Found', json.dumps(result))
        self.assertEqual('not_requested', result['details']['dns']['dmarc']['status'])

    def test_forged_pass_with_no_identifiers_and_signature_only_cannot_pass(self):
        result = scan_email(b'From: user@example.com\nAuthentication-Results: forged; spf=pass; dkim=pass; dmarc=pass\nDKIM-Signature: d=example.com; b=test\n\n')
        self.assertIsNone(result['details']['authentication_results'][0]['aligned_pass_relaxed'])
        self.assertNotEqual('no_warning', result['threat_level'])

    def test_dkim_only_pass_null_path_spf_and_ambiguous_results(self):
        self.assertTrue(parse_results('mx; dkim=pass header.d=mail.example.com', 'example.com')['aligned_pass_relaxed'])
        self.assertFalse(parse_results('mx; dkim=pass header.d=mail.example.com', 'example.com')['aligned_pass_strict'])
        self.assertTrue(parse_results('mx; spf=pass smtp.helo=example.com', 'example.com', True)['aligned_pass_relaxed'])
        self.assertIsNone(parse_results('mx; spf=pass smtp.helo=example.com', 'example.com', False)['aligned_pass_relaxed'])
        for value in ('mx; spf=pass smtp.mailfrom=example.com; spf=fail smtp.mailfrom=example.org',
                      'mx; spf=invented smtp.mailfrom=example.com',
                      'mx; dkim=pass header.d=example.com header.d=example.org',
                      'mx; dkim=temperror header.d=example.com'):
            self.assertIsNone(parse_results(value, 'example.com')['aligned_pass_relaxed'])

    def test_current_strict_dns_policy_and_signature_cannot_override_reported_identity(self):
        raw = b'From: a@example.com\nAuthentication-Results: mx; spf=pass smtp.mailfrom=mail.example.com; dkim=fail header.d=evil.org\nDKIM-Signature: d=example.com; b=test\n\n'
        with patch('core.email_scanner.lookup_policy', return_value={
            'spf': {'status': 'present'}, 'dmarc': {'status': 'present', 'policy': 'reject', 'aspf': 's', 'adkim': 's'}}):
            result = scan_email(raw, True)
        row = result['details']['authentication_results'][0]
        self.assertTrue(row['aligned_pass_relaxed'])
        self.assertFalse(row['aligned_pass_strict'])
        self.assertFalse(row['policy_aligned_pass'])
        self.assertEqual('use_caution', result['threat_level'])

    def test_headers_not_merged_and_semicolons_in_comments_are_ignored(self):
        result = scan_email(b'From: user@example.com\nAuthentication-Results: first; spf=pass smtp.mailfrom=evil.org\nAuthentication-Results: second; dkim=fail header.d=example.com\n\n')
        rows = result['details']['authentication_results']
        self.assertEqual(2, len(rows))
        self.assertTrue(all(row['aligned_pass_relaxed'] is False for row in rows))
        parsed = parse_results('mx; spf=pass (note; dmarc=fail (nested)); smtp=x; dkim=pass header.d="example.com"', 'example.com')
        self.assertTrue(parsed['aligned_pass_strict'])
        self.assertEqual(['spf', 'dkim'], [m['method'] for m in parsed['methods']])
        self.assertIsNone(parse_results('mx; dkim=pass header.d=example.com (broken', 'example.com')['aligned_pass_relaxed'])

    def test_five_links_deduplicated_and_attachments_not_scanned(self):
        raw = ('From: user@example.com\nContent-Type: multipart/mixed; boundary=b\n\n--b\nContent-Type: text/plain\n\n'
               + ' '.join('https://example.com/' + str(i) for i in range(8))
               + ' https://example.com/0\n--b\nContent-Type: text/plain\nContent-Disposition: attachment; filename=x.txt\n\nhttps://private.example.org\n--b--\n').encode()
        with patch('core.email_scanner.scan_link', wraps=scan_link) as link:
            result = scan_email(raw)
        self.assertEqual(5, link.call_count)
        self.assertEqual(8, result['details']['email_metadata']['links_found'])
        self.assertNotIn('private.example.org', json.dumps(result))

    def test_dns_requires_literal_consent_and_policy_does_not_authenticate(self):
        with patch('core.email_scanner.lookup_policy') as lookup:
            scan_email(self.fixture('pass'), False)
            scan_email(self.fixture('pass'), 'false')
            lookup.assert_not_called()
            lookup.return_value = {'spf': {'status': 'present'}, 'dmarc': {'status': 'present', 'policy': 'reject', 'aspf': 's', 'adkim': 's'}}
            result = scan_email(self.fixture('pass'), True)
            lookup.assert_called_once_with('mail.example.com', None)
            self.assertEqual('live_dns', result['details']['authentication_results'][0]['alignment_policy_source'])
            self.assertFalse(result['details']['authentication_results'][0]['trusted'])

    def test_empty_multiple_from_and_malformed_inputs_are_inconclusive(self):
        for raw in (b'', b'body only', b'From: a@example.com\nFrom: b@example.org\n\n', b'From: a@example.com, b@example.org\n\n'):
            with self.subTest(raw=raw):
                self.assertEqual('inconclusive', scan_email(raw)['lookup_status'])

    def test_encoded_display_name_and_dns_outage_remain_explicit(self):
        from email.header import Header
        name = Header('support@example.com', 'utf-8').encode()
        result = scan_email(('From: ' + name + ' <a@example.org>\n\n').encode())
        self.assertIn('display_name_spoofing', [row['signal'] for row in result['evidence']])
        with patch('core.email_scanner.lookup_policy', return_value={
            'spf': {'status': 'unavailable'}, 'dmarc': {'status': 'unavailable'}}):
            result = scan_email(self.fixture('pass'), True)
        self.assertEqual('inconclusive', result['lookup_status'])
        self.assertEqual('unavailable', result['details']['dns']['dmarc']['status'])


class EmailDNSPolicyTest(unittest.TestCase):
    def resolver(self, answers):
        resolver = MagicMock()
        def query(name, kind, **kwargs):
            self.assertEqual('TXT', kind)
            self.assertEqual({'lifetime': 5, 'search': False}, kwargs)
            value = answers.get(name, dns.resolver.NoAnswer())
            if isinstance(value, Exception):
                raise value
            return [type('TXT', (), {'strings': [chunk.encode() for chunk in row]})() for row in value]
        resolver.resolve.side_effect = query
        return resolver

    def test_dns_split_txt_policy_and_organizational_fallback(self):
        resolver = self.resolver({'mail.example.com.': [['v=spf1 ', '-all']],
                                  '_dmarc.example.com.': [['v=DMARC1; p=reject;', ' sp=quarantine; aspf=s; adkim=r']]})
        result = lookup_policy('mail.example.com', resolver)
        self.assertEqual('present', result['spf']['status'])
        self.assertEqual('quarantine', result['dmarc']['policy'])
        self.assertEqual('example.com', result['dmarc']['domain'])
        self.assertEqual('s', result['dmarc']['aspf'])
        self.assertEqual(5, resolver.timeout)
        self.assertEqual(5, resolver.lifetime)

    def test_dns_timeout_absent_and_multiple_policies_distinguished(self):
        resolver = self.resolver({'example.com.': dns.exception.Timeout(), '_dmarc.example.com.': [['v=DMARC1; p=reject'], ['v=DMARC1; p=none']]})
        result = lookup_policy('example.com', resolver)
        self.assertEqual('unavailable', result['spf']['status'])
        self.assertEqual('invalid', result['dmarc']['status'])
        self.assertIsNone(result['dmarc']['policy'])
        self.assertEqual('absent', lookup_policy('example.org', self.resolver({}))['dmarc']['status'])

    def test_valid_policies_and_invalid_alignment_tags(self):
        for policy in ('none', 'quarantine', 'reject'):
            with self.subTest(policy=policy):
                dns_result = lookup_policy('example.com', self.resolver({'_dmarc.example.com.': [[f'v=DMARC1; p={policy}']]}))
                self.assertEqual(policy, dns_result['dmarc']['policy'])
        invalid = lookup_policy('example.com', self.resolver({'_dmarc.example.com.': [['v=DMARC1; p=reject; aspf=invalid']]}))
        self.assertEqual('invalid', invalid['dmarc']['status'])


class EmailEndpointTest(unittest.IsolatedAsyncioTestCase):
    async def test_upload_closed_response_no_store_and_dns_opt_in(self):
        import main
        stream = io.BytesIO((FIXTURES / 'email_pass.eml').read_bytes())
        with patch('core.email_scanner.lookup_policy') as lookup:
            response = await main.scan_email_endpoint(UploadFile(filename='fixture.eml', file=stream), False)
            lookup.assert_not_called()
        self.assertTrue(stream.closed)
        self.assertIn('no-store', response.headers['cache-control'])
        self.assertEqual('email', json.loads(response.body)['scan_type'])
