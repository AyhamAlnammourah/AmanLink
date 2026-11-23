import asyncio
import email.message
import io
import unittest
from unittest.mock import AsyncMock, patch

from core.redirect_analysis import inspect_refresh, observe
from core.target_analyzer import analyze_target, finish_target, parse_target, ip_facts
from external.target_reputation import project_record


class TargetParsingTest(unittest.TestCase):
    def test_one_input_classification_and_normalization(self):
        cases = [
            (' EXAMPLE.ORG. ', 'domain', 'example.org'),
            ('bücher.de', 'domain', 'xn--bcher-kva.de'),
            ('https://example.org/path?q=sample#fragment', 'url', 'example.org'),
            ('docs.example.org/guide', 'url', 'docs.example.org'),
            ('192.0.2.7', 'ipv4', '192.0.2.7'),
            ('[2001:0db8::7]', 'ipv6', '2001:db8::7'),
            ('https://[2001:db8::7]/file', 'url', '2001:db8::7'),
        ]
        for value, kind, host in cases:
            with self.subTest(kind=kind, host=host):
                parsed = parse_target(value)
                self.assertEqual((kind, host), (parsed.kind, parsed.host))
        parsed = parse_target('http://docs.example.org:8080/path?a=one&b=two#fragment')
        self.assertEqual('example.org', parsed.registered_domain)
        self.assertEqual(8080, parsed.port)
        self.assertEqual(2, parsed.parameters)
        self.assertNotIn('fragment', parsed.public_url)

    def test_rejects_ambiguous_or_unsupported_addresses(self):
        for value in ('file:///local', 'example.org another.example', 'example.org\\path', '127.1',
                      '0127.0.0.1', '0x7f.0x00.0x00.0x01', '192.0.2.0/24', 'fe80::1%eth0',
                      'https://[2001:db8::1]junk/', 'https://example.org:0/', 'https://exa%2fmple.org',
                      'address@example.org', '.example.org', 'https://example.org\r\nheader'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_target(value)
        self.assertEqual('loopback', ip_facts('::ffff:127.0.0.1')['scope'])
        self.assertEqual('special_use', ip_facts('192.0.2.1')['scope'])


class TargetOrchestrationTest(unittest.IsolatedAsyncioTestCase):
    async def test_no_network_without_permission_or_for_nonpublic_ip(self):
        with patch('core.target_analyzer.dns_report') as dns, patch('core.target_analyzer.lookup_record') as vt, \
                patch('core.target_analyzer.isolated_redirects') as redirect, patch('core.target_analyzer.registration') as rdap:
            first = await analyze_target('https://example.org/?token=private&next=/setup#opaque')
            private = await analyze_target('::1', dns_consent=True, http_consent=True, reputation_consent=True)
            credentials = await analyze_target('https://user:secret@example.org/', dns_consent=True,
                                               http_consent=True, reputation_consent=True)
            for observer in (dns, vt, redirect, rdap):
                observer.assert_not_called()
        self.assertEqual('not_requested', first['domain_info']['dns']['status'])
        self.assertNotIn('opaque', str(first))
        self.assertNotIn('token=private', str(first))
        self.assertIn('redirect_parameter_name', [item['signal'] for item in first['url_analysis']['evidence']])
        self.assertEqual('loopback', private['ip_info']['addresses'][0]['scope'])
        self.assertIsNone(private['url_analysis']['verdict'])
        self.assertEqual('not_supported', private['ip_info']['open_ports']['status'])
        self.assertTrue(credentials['target']['credentials_present'])
        self.assertNotIn('user:secret', str(credentials))

    async def test_parallel_modules_receive_only_relevant_inputs_and_keep_partial_results(self):
        observer_started = asyncio.Event()

        async def dns(host):
            self.assertEqual('docs.example.org', host)
            await asyncio.wait_for(observer_started.wait(), 2)
            return {'status': 'partial', 'records': {'A': {'status': 'completed', 'records': ['93.184.215.14']}}}

        async def domain_reputation(kind, value, consent):
            observer_started.set()
            return {'status': 'completed', 'source': 'VirusTotal', 'vendor_counts': {'malicious': 1}}

        async def url_reputation(url):
            raise RuntimeError('sensitive details must stay private')

        with patch('core.target_analyzer.dns_report', side_effect=dns), \
                patch('core.target_analyzer.lookup_record', side_effect=domain_reputation) as provider, \
                patch('core.target_analyzer.registration', return_value={'status': 'unavailable'}) as rdap, \
                patch('core.target_analyzer.dns_record', new=AsyncMock(return_value={'status': 'not_found', 'records': []})), \
                patch('core.target_analyzer.url_reputation', side_effect=url_reputation), \
                patch('core.target_analyzer.isolated_redirects', return_value={'status': 'inconclusive', 'hops': []}) as redirect:
            result = await analyze_target('https://docs.example.org/path?q=1#fragment', dns_consent=True,
                                          http_consent=True, reputation_consent=True)
        rdap.assert_called_once_with('example.org')
        redirect.assert_called_once_with('https://docs.example.org/path?q=1', True, include_details=True)
        provider.assert_any_await('domains', 'docs.example.org', True)
        provider.assert_any_await('ip_addresses', '93.184.215.14', True)
        self.assertEqual('partial', result['domain_info']['dns']['status'])
        self.assertEqual('unavailable', result['domain_info']['registration']['status'])
        self.assertEqual('unavailable', result['url_analysis']['reputation']['status'])
        self.assertEqual('93.184.215.14', result['ip_info']['addresses'][0]['address'])
        self.assertNotIn('sensitive details', str(result))


class TargetNetworkProjectionTest(unittest.TestCase):
    def test_result_uses_completed_exact_url_findings_and_tls_evidence(self):
        def report(provider_status, trace_reason=None):
            return {'url_analysis': {'verdict': 'no_warning', 'status': 'completed', 'evidence': [],
                    'reputation': {'providers': {'virustotal': {'status': provider_status, 'source': 'VirusTotal',
                        'findings': [{'severity': 'potential_threat'}]}}}},
                    'redirect_chain': {'reason': trace_reason},
                    'domain_info': {'reputation': {'status': 'completed', 'vendor_counts': {'malicious': 99}}}}

        pending = finish_target(report('pending'))['assessment']
        self.assertEqual('no_warning', pending['verdict'])
        self.assertEqual(['local'], pending['coverage'])
        vt = finish_target(report('reported'))['assessment']
        self.assertEqual('potential_threat', vt['verdict'])
        self.assertEqual('VirusTotal', vt['evidence'][0]['source'])
        self.assertTrue(vt['evidence'][0]['explanation']['ar'])
        tls = finish_target(report('unavailable', 'certificate_verification_failed'))['assessment']
        self.assertEqual('use_caution', tls['verdict'])
        self.assertEqual('tls_verification_failed', tls['evidence'][0]['signal'])

    def test_passive_ip_record_does_not_return_ports_or_fabricate_provider_counts(self):
        base = {'type': 'ip_address', 'id': '93.184.215.14', 'attributes': {
            'asn': 1234, 'as_owner': 'Fixture network', 'country': 'JO', 'port_info': [{'port': 443}],
            'last_analysis_stats': {'malicious': 0, 'suspicious': 1, 'harmless': 42, 'undetected': 3}}}
        output = project_record(base, 'ip_addresses', '93.184.215.14')
        self.assertEqual(1, output['vendor_counts']['suspicious'])
        self.assertEqual(1234, output['network']['asn'])
        self.assertNotIn('port_info', str(output))
        self.assertEqual('inconclusive', project_record(base, 'ip_addresses', '93.184.215.15')['status'])
        base['attributes']['last_analysis_stats'] = {'malicious': False, 'harmless': 0}
        self.assertNotIn('vendor_counts', project_record(base, 'ip_addresses', '93.184.215.14'))

    def test_meta_refresh_is_inert_and_redirect_report_redacts_query(self):
        class Response:
            headers = email.message.Message()
            fp = io.BytesIO(b'<head><script>location="/ignored"</script>'
                            b'<template><meta http-equiv="refresh" content="0; url=/ignored"></template>'
                            b'<meta http-equiv="refresh" content="0; url=/destination?token=private"></head>')

            def read(self, size):
                self.read_limit = size
                return self.fp.read(size)

        response = Response()
        response.headers['Content-Type'] = 'text/html'
        kind, destination, size = inspect_refresh(response)
        self.assertEqual('meta_refresh', kind)
        self.assertEqual('/destination?token=private', destination)
        self.assertEqual(8192, response.read_limit)
        fetches = iter([(301, ['/start'], [], {}), (200, [], [], {
            'refresh_status': kind, 'refresh_destination': destination, 'body_bytes_read': size}),
            (200, [], [], {'tls': {'status': 'completed', 'version': 'TLSv1.3'}, 'headers': {'content-type': 'text/plain'}})])
        result = observe('https://example.org/?a=secret', True, lambda *_args, **_kwargs: next(fetches), include_details=True)
        self.assertEqual('https://example.org/destination', result['final_url'])
        self.assertEqual([301, 200, 200], [hop['http_status'] for hop in result['hops']])
        self.assertEqual('meta_refresh', result['hops'][1]['redirect_type'])
        self.assertNotIn('token=', str(result))
        self.assertNotIn('secret', str(result))
