import io
import json
import os
import socket
import subprocess
import unittest
from unittest.mock import Mock, patch
import httpx
from core import redirect_analysis as redirects
import main


class RedirectAnalysisTest(unittest.TestCase):
    def test_no_consent_or_invalid_input_never_spawns_or_fetches(self):
        fetch=Mock()
        self.assertEqual('consent_required',redirects.observe('https://example.com',False,fetch)['reason'])
        fetch.assert_not_called()
        with patch.object(redirects.subprocess,'Popen') as spawn:
            for value in ['file:///etc/passwd','javascript:alert(1)','ftp://example.com','https://u:p@example.com','https://example.com:8443','http://example.com:443','https://example.com/\r\nCookie:x','https://example.com\\@host']:
                self.assertEqual('invalid_url',redirects.isolated_redirects(value,True)['reason'],value)
            self.assertEqual('consent_required',redirects.isolated_redirects('https://example.com',False)['reason'])
            spawn.assert_not_called()

    def test_relative_chain_and_final_registered_domain_are_real_observations(self):
        fetch=Mock(side_effect=[(302,['/next']),(301,['https://www.jordanpost.com.jo/']),(200,[])])
        result=redirects.observe('http://example.com/start',True,fetch)
        self.assertEqual('complete',result['status']);self.assertEqual('jordanpost.com.jo',result['final_registered_domain'])
        self.assertEqual([302,301,200],[r['http_status'] for r in result['hops']])
        self.assertEqual('http://example.com/next',str(fetch.call_args_list[1].args[0]))
        self.assertEqual(0,result['body_bytes_read'])

    def test_hop_limit_is_exactly_five_redirects_and_loop_stops(self):
        counter=iter(range(9))
        fetch=Mock(side_effect=lambda *_:(302,['/hop'+str(next(counter))]))
        result=redirects.observe('https://example.com/start',True,fetch)
        self.assertEqual('hop_limit',result['reason']);self.assertEqual(6,fetch.call_count);self.assertIsNone(result['final_registered_domain'])
        fetch=Mock(return_value=(302,['/']))
        self.assertEqual('loop',redirects.observe('https://example.com/',True,fetch)['reason']);self.assertEqual(1,fetch.call_count)

    def test_each_destination_is_revalidated_and_non_http_is_never_requested(self):
        fetch=Mock(return_value=(302,['data:text/html,unsafe']))
        result=redirects.observe('https://example.com',True,fetch)
        self.assertEqual('invalid_url',result['reason']);self.assertEqual(1,fetch.call_count)
        wire=Mock(side_effect=[(302,['http://127.0.0.1/private']),redirects.StopLookup('blocked_or_dns')])
        result=redirects.observe('https://example.com',True,wire)
        self.assertEqual('blocked_or_dns',result['reason']);self.assertEqual(1,len(result['hops']))

    def test_private_and_obfuscated_ip_ranges_never_open_socket(self):
        with patch.object(redirects.socket,'socket') as wire:
            for host in ['127.0.0.1','10.0.0.1','169.254.169.254','100.64.0.1','224.0.0.1','[::1]','[fc00::1]','[fe80::1]','[::ffff:127.0.0.1]']:
                result=redirects.observe('http://'+host,True)
                self.assertEqual('blocked_or_dns',result['reason'],host)
            wire.assert_not_called()

    def test_unbuffered_headers_stop_before_any_large_or_compressed_body(self):
        header=b'HTTP/1.1 200 OK\r\nContent-Encoding: gzip\r\nContent-Length: 10000000\r\nServer: nginx/1.24.0\r\nX-Powered-By: PHP/8.2.1\r\nSet-Cookie: SID=not-forwarded\r\n\r\n'
        data=io.BytesIO(header+b'x'*100000)
        wire=Mock();wire.recv.side_effect=lambda n:data.read(n)
        with patch.object(redirects,'resolve_public',return_value=['8.8.8.8']),patch.object(redirects.socket,'socket',return_value=wire):
            status,locations,hints=redirects.fetch_headers(redirects.validate_url('http://example.com/path?q=ok'),redirects.time.monotonic()+5)
        self.assertEqual(200,status);self.assertEqual([],locations);self.assertEqual(len(header),data.tell())
        self.assertEqual([{'technology':'nginx','source_header':'server'},{'technology':'php','source_header':'x-powered-by'}],hints)
        self.assertNotIn('1.24.0',json.dumps(hints));self.assertNotIn('8.2.1',json.dumps(hints))
        wire.connect.assert_called_once_with(('8.8.8.8',80))
        sent=wire.sendall.call_args.args[0]
        self.assertIn(b'Host: example.com\r\n',sent)
        for name in [b'Cookie:',b'Authorization:',b'Referer:',b'Proxy-Authorization:']:self.assertNotIn(name,sent)
        self.assertTrue(all(call.args[0]==1 for call in wire.recv.call_args_list))

    def test_tls_uses_original_name_and_public_pinned_socket(self):
        data=io.BytesIO(b'HTTP/1.1 200 OK\r\n\r\n');wire=Mock();wire.recv.side_effect=lambda n:data.read(n)
        context=Mock();context.wrap_socket.return_value=wire
        with patch.object(redirects,'resolve_public',return_value=['8.8.8.8']) as dns,patch.object(redirects.socket,'socket',return_value=wire),patch.object(redirects.ssl,'create_default_context',return_value=context) as tls:
            redirects.fetch_headers(redirects.validate_url('https://example.com/'),redirects.time.monotonic()+5)
        dns.assert_called_once_with('example.com');tls.assert_called_once_with();context.wrap_socket.assert_called_once_with(wire,server_hostname='example.com')
        wire.connect.assert_called_once_with(('8.8.8.8',443))

    def test_dns_rebinding_on_next_hop_is_blocked_before_second_socket(self):
        data=io.BytesIO(b'HTTP/1.1 302 Found\r\nLocation: /second\r\nSet-Cookie: private=ignored\r\n\r\n')
        wire=Mock();wire.recv.side_effect=lambda n:data.read(n)
        with patch.object(redirects,'resolve_public',side_effect=[['8.8.8.8'],ValueError('blocked_destination')]) as dns,patch.object(redirects.socket,'socket',return_value=wire) as sockets:
            result=redirects.observe('http://example.com/first',True)
        self.assertEqual('blocked_or_dns',result['reason']);self.assertEqual(2,dns.call_count);self.assertEqual(1,sockets.call_count)
        self.assertEqual(1,len(result['hops']));self.assertNotIn('private',json.dumps(result))

    def test_header_limit_and_tls_errors_are_inconclusive(self):
        data=io.BytesIO(b'HTTP/1.1 200 OK\r\nX-Long: '+b'a'*20000+b'\r\n\r\n')
        wire=Mock();wire.recv.side_effect=lambda n:data.read(n)
        with patch.object(redirects,'resolve_public',return_value=['8.8.8.8']),patch.object(redirects.socket,'socket',return_value=wire):
            self.assertEqual('headers_too_large',redirects.observe('http://example.com',True)['reason'])
        self.assertLessEqual(data.tell(),16384)
        result=redirects.observe('https://example.com',True,Mock(side_effect=OSError('PRIVATE_FAILURE')))
        self.assertEqual('network_error',result['reason']);self.assertNotIn('PRIVATE_FAILURE',json.dumps(result))

    def test_rate_limit_missing_ambiguous_headers_and_unsupported_responses(self):
        for response,reason in [((429,[]),'rate_limited'),((302,[]),'invalid_location'),((302,['/a','/b']),'invalid_location'),((302,['x'*2001]),'invalid_location'),((304,[]),'unsupported_response')]:
            self.assertEqual(reason,redirects.observe('https://example.com',True,Mock(return_value=response))['reason'])
        result=redirects.observe('https://example.com?token=PRIVATE_VALUE&x=normal',True,Mock(return_value=(404,[])))
        self.assertEqual('complete',result['status']);self.assertNotIn('PRIVATE_VALUE',json.dumps(result));self.assertIn('normal',result['hops'][0]['url'])

    def test_technology_headers_are_unverified_allowlisted_hints_only(self):
        hints=[{'technology':'nginx','source_header':'server'},
               {'technology':'php','source_header':'x-powered-by'},
               {'technology':'unknown_product','source_header':'server'},
               {'technology':'express','source_header':'server'}]
        result=redirects.observe('https://example.com',True,Mock(return_value=(200,[],hints)))
        self.assertEqual('complete',result['status'])
        self.assertEqual(hints[:2],result['hops'][0]['technology_hints'])
        self.assertNotIn('threat_level',result)
        self.assertNotIn('version',json.dumps(result).lower())

    def test_total_deadline_timeout_kills_reaps_and_inherits_no_secrets(self):
        process=Mock();process.communicate.side_effect=[subprocess.TimeoutExpired('worker',5),(b'',b'')];process.poll.return_value=0
        with patch.dict(os.environ,{'ENGINE_API_SECRET':'PRIVATE_FIXTURE','HTTP_PROXY':'http://private','GEMINI_API_KEY':'PRIVATE_FIXTURE'}),patch.object(redirects.subprocess,'Popen',return_value=process) as spawn:
            result=redirects.isolated_redirects('https://example.com/private?token=x',True)
        self.assertEqual('timeout',result['reason']);process.kill.assert_called_once();self.assertEqual(2,process.communicate.call_count)
        call=spawn.call_args;self.assertIn('-I',call.args[0]);self.assertIn('-B',call.args[0]);self.assertNotIn('example.com',' '.join(call.args[0]))
        self.assertNotIn('ENGINE_API_SECRET',call.kwargs['env']);self.assertNotIn('HTTP_PROXY',call.kwargs['env']);self.assertEqual(subprocess.DEVNULL,call.kwargs['stderr'])

    def test_actual_isolated_process_rejects_private_address_without_network(self):
        result=redirects.isolated_redirects('http://127.0.0.1/private-synthetic',True)
        self.assertEqual('blocked_or_dns',result['reason']);self.assertEqual([],result['hops'])

    def test_expired_startup_budget_never_releases_url_to_worker(self):
        process=Mock();process.communicate.return_value=(b'',b'');process.poll.return_value=0
        with patch.object(redirects.subprocess,'Popen',return_value=process),patch.object(redirects.time,'monotonic',side_effect=[0,6]):
            self.assertEqual('timeout',redirects.isolated_redirects('https://example.com',True)['reason'])
        process.kill.assert_called_once();process.communicate.assert_called_once_with()

    def test_worker_capacity_and_crash_are_explicit(self):
        with patch.object(redirects,'_slots') as slots,patch.object(redirects.subprocess,'Popen') as spawn:
            slots.acquire.return_value=False
            self.assertEqual('busy',redirects.isolated_redirects('https://example.com',True)['reason']);spawn.assert_not_called()
        process=Mock();process.communicate.return_value=(b'invalid-output',b'');process.returncode=1;process.poll.return_value=1
        with patch.object(redirects.subprocess,'Popen',return_value=process):
            self.assertEqual('worker_unavailable',redirects.isolated_redirects('https://example.com',True)['reason'])


class RedirectEndpointTest(unittest.IsolatedAsyncioTestCase):
    async def test_engine_auth_and_consent_gate(self):
        with patch.object(main.settings,'engine_api_secret','synthetic-redirect-fixture'),patch.object(redirects.subprocess,'Popen') as spawn:
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app,client=('127.0.0.1',1234)),base_url='http://engine.test') as client:
                self.assertEqual(403,(await client.post('/extract/redirects',json={'url':'https://example.com','user_consent':True})).status_code)
                result=await client.post('/extract/redirects',headers={'X-Engine-Secret':'synthetic-redirect-fixture'},json={'url':'https://example.com','user_consent':False})
                self.assertEqual(200,result.status_code);self.assertEqual('consent_required',result.json()['reason']);self.assertEqual('no-store',result.headers['cache-control'])
            spawn.assert_not_called()
