"""Security invariants with synthetic peers, DNS and transports; never fetch targets."""
import asyncio
import io
import json
import logging
import json
import unittest
from unittest.mock import patch,Mock
import httpx
import main
from core.public_http import PublicHTTPTransport,PublicAsyncHTTPTransport,is_public,resolve_public,protect_transport_logs
from core.request_security import RequestSecurity,valid_secret,private_peer,_log_request_failure

class PublicNetworkTest(unittest.TestCase):
 def test_nonpublic_transition_and_obfuscated_destinations_blocked(self):
  for ip in ['127.0.0.1','10.0.0.1','172.16.0.1','192.168.1.1','169.254.169.254','0.0.0.0','100.64.0.1','224.0.0.1','::1','fc00::1','fe80::1','::ffff:127.0.0.1','64:ff9b::7f00:1','2002:7f00:1::','fec0::1','2130706433','0x7f000001']:
   with self.subTest(ip=ip):self.assertFalse(is_public(ip))
  self.assertTrue(is_public('8.8.8.8'));self.assertTrue(is_public('2606:4700:4700::1111'))
 def test_mixed_public_private_dns_answers_rejected(self):
  resolver=Mock();resolver.resolve.side_effect=[['8.8.8.8'],['::1']]
  with patch('core.public_http.dns.resolver.Resolver',return_value=resolver):
   with self.assertRaises(ValueError):resolve_public('synthetic.example')
 def test_actual_transport_is_pinned_once_with_original_sni_host_and_tls_verification(self):
  captured=[]
  def wire(request):captured.append(request);return httpx.Response(200,content=b'{}')
  with patch('core.public_http.resolve_public',side_effect=[['8.8.8.8'],['127.0.0.1']]) as dns,patch.object(httpx.HTTPTransport,'handle_request',side_effect=wire):
   with httpx.Client(transport=PublicHTTPTransport(),trust_env=False) as client:client.get('https://service.example/data')
  self.assertEqual(1,dns.call_count);self.assertEqual('8.8.8.8',captured[0].url.host)
  self.assertEqual('service.example',captured[0].headers['Host']);self.assertEqual('service.example',captured[0].extensions['sni_hostname'])
 def test_unsafe_schemes_ports_credentials_never_reach_transport(self):
  with patch.object(httpx.HTTPTransport,'handle_request') as wire:
   with httpx.Client(transport=PublicHTTPTransport(),trust_env=False) as client:
    for url in ['http://service.example','https://service.example:8443','https://user:pass@service.example']:
     with self.assertRaises(httpx.ConnectError):client.get(url)
   wire.assert_not_called()
 def test_http_transport_logs_suppressed_even_at_debug(self):
  stream=io.StringIO();handler=logging.StreamHandler(stream);logger=logging.getLogger('httpx');old=logger.level;logger.setLevel(logging.DEBUG);logger.addHandler(handler)
  try:
   protect_transport_logs();logger.warning('Synthetic PRIVATE_URL SECRET_HEADER');self.assertEqual('',stream.getvalue())
  finally:logger.removeHandler(handler);logger.setLevel(old)

class SecurityAuditLogTest(unittest.TestCase):
 def test_request_failure_audit_is_structured_and_excludes_raw_input_and_ip(self):
  stream=io.StringIO();handler=logging.StreamHandler(stream);logger=logging.getLogger('amanlink.security');logger.addHandler(handler);old=logger.level;logger.setLevel(logging.WARNING)
  try:_log_request_failure('12345678-1234-4234-8234-123456789abc','POST','/scan/message','RuntimeError','127.0.0.1','synthetic-engine-security-fixture')
  finally:logger.removeHandler(handler);logger.setLevel(old)
  logged=json.loads(stream.getvalue());self.assertEqual('engine.request_failed',logged['event_type']);self.assertEqual('12345678-1234-4234-8234-123456789abc',logged['request_id'])
  self.assertEqual('RuntimeError',logged['exception_class']);self.assertNotIn('PRIVATE_INPUT',stream.getvalue());self.assertNotIn('SECRET_VALUE',stream.getvalue());self.assertNotIn('127.0.0.1',stream.getvalue());self.assertEqual(64,len(logged['ip_fingerprint']))

class EngineSecurityTest(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  fixture=patch.object(main.settings,'engine_api_secret','synthetic-engine-security-fixture');fixture.start();self.addCleanup(fixture.stop)
 async def client(self,peer='127.0.0.1'):
  return httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app,client=(peer,3210)),base_url='http://engine.test')
 async def test_remote_peers_and_forwarded_header_spoofing_rejected(self):
  async with await self.client('8.8.8.8') as client:
   r=await client.get('/health',headers={'X-Engine-Secret':main.settings.engine_api_secret,'X-Forwarded-For':'127.0.0.1'});self.assertEqual(403,r.status_code);self.assertEqual('no-referrer',r.headers['Referrer-Policy'])
  for peer in ['127.0.0.1','::1','10.1.2.3','192.168.2.3','fc00::1']:self.assertTrue(private_peer(peer))
  for peer in ['0.0.0.0','169.254.1.1','100.64.0.1','8.8.8.8']:self.assertFalse(private_peer(peer))
 async def test_empty_default_nonascii_or_wrong_secret_fails_closed_constant_time(self):
  for key in ['','changeme-amanlink-secret']:
   self.assertFalse(valid_secret(key,key))
  with patch('core.request_security.hmac.compare_digest',return_value=True) as compare:
   self.assertTrue(valid_secret('synthetic','configured-fixture'));compare.assert_called_once_with(b'synthetic',b'configured-fixture')
  self.assertFalse(valid_secret('عربي','fixture'))
 async def test_validation_never_echoes_raw_input(self):
  async with await self.client() as client:
   r=await client.post('/scan/phone',json={'phone':'PRIVATE_INPUT'*10},headers={'X-Engine-Secret':main.settings.engine_api_secret});self.assertEqual(422,r.status_code);self.assertNotIn('PRIVATE_INPUT',r.text)
   r=await client.post('/scan/message',json={'text':'okay','source':'sms','qr_urls':['PRIVATE_URL'*1000]},headers={'X-Engine-Secret':main.settings.engine_api_secret});self.assertEqual(422,r.status_code);self.assertNotIn('PRIVATE_URL',r.text)
 async def test_declared_upload_size_blocked_before_multipart_parser(self):
  async with await self.client() as client:
   r=await client.post('/scan/file',content=b'',headers={'X-Engine-Secret':main.settings.engine_api_secret,'Content-Length':str(18*1024*1024),'Content-Type':'multipart/form-data; boundary=test'});self.assertEqual(413,r.status_code)
 async def test_chunked_body_cap_and_ocr_rate_limit_without_reading_or_logging_content(self):
  touched=[]
  async def target(scope,receive,send):
   while (await receive()).get('more_body'):pass
   touched.append(True);await send({'type':'http.response.start','status':200,'headers':[]});await send({'type':'http.response.body','body':b'ok'})
  app=RequestSecurity(target,secret=lambda:'synthetic-secret',clock=lambda:10)
  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://engine.test') as client:
   async def chunks():
    for _ in range(7):yield b'x'*(1024*1024)
   r=await client.post('/extract/message',content=chunks(),headers={'X-Engine-Secret':'synthetic-secret'});self.assertEqual(413,r.status_code);self.assertFalse(touched)
   for _ in range(29):self.assertEqual(200,(await client.post('/extract/message',content=b'{}',headers={'X-Engine-Secret':'synthetic-secret'})).status_code)
   self.assertEqual(429,(await client.post('/extract/message',content=b'{}',headers={'X-Engine-Secret':'synthetic-secret'})).status_code)
 async def test_engine_docs_not_exposed_and_responses_no_store(self):
  async with await self.client() as client:
   r=await client.get('/openapi.json',headers={'X-Engine-Secret':main.settings.engine_api_secret});self.assertEqual(404,r.status_code);self.assertEqual('nosniff',r.headers['X-Content-Type-Options']);self.assertIn('no-store',r.headers['Cache-Control'])
 async def test_slow_upload_body_deadline_is_enforced_before_processing(self):
  async def target(scope,receive,send):await receive()
  app=RequestSecurity(target,secret=lambda:'synthetic-secret',body_timeout=.01)
  async def slow():await asyncio.sleep(.05);yield b'harmless'
  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://engine.test') as client:
   r=await client.post('/scan/file',content=slow(),headers={'X-Engine-Secret':'synthetic-secret'});self.assertEqual(408,r.status_code)
 async def test_ocr_upload_is_closed_even_when_magic_bytes_are_invalid(self):
  from fastapi import UploadFile,HTTPException
  stream=io.BytesIO(b'MZ harmless synthetic non-image')
  with self.assertRaises(HTTPException) as error:await main.extract_message_endpoint(UploadFile(filename='pretend.png',file=stream))
  self.assertEqual(422,error.exception.status_code);self.assertTrue(stream.closed)
 async def test_unhandled_exception_is_class_only_in_logs_and_generic_unavailable_response(self):
  async def target(scope,receive,send):raise RuntimeError('PRIVATE_EXCEPTION_SECRET')
  app=RequestSecurity(target,secret=lambda:'synthetic-secret')
  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://engine.test') as client:
   with self.assertLogs('amanlink.security',level='WARNING') as logs:
    r=await client.post('/scan/file',content=b'harmless',headers={'X-Engine-Secret':'synthetic-secret'})
   self.assertEqual(503,r.status_code);self.assertNotIn('PRIVATE_EXCEPTION_SECRET',r.text);self.assertNotIn('PRIVATE_EXCEPTION_SECRET',' '.join(logs.output));self.assertIn('RuntimeError',' '.join(logs.output))

if __name__=='__main__':unittest.main()
