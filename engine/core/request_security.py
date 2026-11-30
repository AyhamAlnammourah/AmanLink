"""ASGI limits before multipart parsing, independent of forwarded client headers."""
import hmac
import asyncio
import ipaddress
import logging
import time
import json
import re
import uuid
from datetime import datetime, timezone
from collections import OrderedDict, deque
from starlette.responses import JSONResponse
from core.image_privacy import MAX_IMAGE_PRIVACY_REQUEST_BYTES
from core.resource_limits import MachineGate, ResourceUnavailable

HEAVY_UPLOAD_PATHS = {'/extract/image-inspect', '/extract/image-scrub', '/extract/message',
                      '/extract/auto-probe', '/scan/auto-file', '/scan/file', '/scan/qr', '/scan/email'}

def private_peer(value):
    try:
        ip=ipaddress.ip_address(value)
        return ip.is_loopback or any(ip in n for n in (
            ipaddress.ip_network('10.0.0.0/8'),ipaddress.ip_network('172.16.0.0/12'),
            ipaddress.ip_network('192.168.0.0/16'),ipaddress.ip_network('fc00::/7')) if ip.version==n.version)
    except ValueError:return False

def valid_secret(provided,expected):
    return bool(expected) and expected!='changeme-amanlink-secret' and hmac.compare_digest(provided.encode('utf-8'),expected.encode('utf-8'))

class BodyLimitExceeded(Exception):pass
class BodyDeadlineExceeded(Exception):pass

def _log_request_failure(request_id, method, path, exception_class, peer, secret):
    peer_fingerprint=hmac.new(str(secret).encode('utf-8'),peer.encode('utf-8'),digestmod='sha256').hexdigest() if secret else None
    logging.getLogger('amanlink.security').warning(json.dumps({
        'timestamp':datetime.now(timezone.utc).isoformat(),
        'event_type':'engine.request_failed','severity':'warning','request_id':request_id,
        'operation':method+' '+path,'exception_class':exception_class,
        'ip_fingerprint':peer_fingerprint,
    },separators=(',',':')))

class RequestSecurity:
    def __init__(self,app,secret,clock=time.monotonic,body_timeout=30):self.app=app;self.secret=secret;self.clock=clock;self.windows=OrderedDict();self.body_timeout=body_timeout
    async def __call__(self,scope,receive,send):
        if scope['type']!='http':return await self.app(scope,receive,send)
        async def reject(status,message,headers=None):
            await JSONResponse({'detail':message},status_code=status,headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer',**(headers or {})})(scope,receive,send)
        peer=(scope.get('client') or ('',0))[0]
        if not private_peer(peer):return await reject(403,'Private engine network only / المحرك متاح للشبكة الخاصة فقط')
        path=scope['path'];headers=dict(scope.get('headers',[]))
        incoming_id=headers.get(b'x-request-id',b'').decode('latin1')
        request_id=incoming_id if re.fullmatch(r'[0-9a-fA-F-]{36}',incoming_id) else str(uuid.uuid4())
        if path!='/health':
            supplied=headers.get(b'x-engine-secret',b'').decode('latin1')
            if not valid_secret(supplied,self.secret()):return await reject(403,'Unauthorized engine request / طلب غير مصرح للمحرك')
        if scope['method']=='POST':
            operation = '/internal/jobs/v1/cancel' if path.startswith('/internal/jobs/v1/') else path
            now=self.clock();key=(peer,operation);window=self.windows.setdefault(key,deque());self.windows.move_to_end(key)
            while window and window[0]<=now-60:window.popleft()
            limit=30 if path.startswith('/extract/') or path in ('/scan/target','/scan/auto-text','/internal/jobs/v1') else 120
            if len(window)>=limit:return await reject(429,'Too many requests / طلبات كثيرة',{'Retry-After':'60'})
            window.append(now)
            while len(self.windows)>2048:self.windows.popitem(last=False)
        cap=17*1024*1024 if path in ('/scan/file','/scan/auto-file','/extract/auto-probe') else 6*1024*1024
        if path=='/scan/target':cap=32*1024
        if path.startswith('/internal/jobs/') or path == '/scan/auto-text':cap=128*1024
        body_timeout = self.body_timeout
        if path in ('/extract/image-inspect', '/extract/image-scrub'):
            cap = MAX_IMAGE_PRIVACY_REQUEST_BYTES
            body_timeout = max(body_timeout, 120)
        if path=='/internal/evaluate':cap=12*1024*1024
        if path in ('/internal/models/train', '/internal/models/compare'):cap=12*1024*1024
        try:
            length=int(headers.get(b'content-length',b'0'))
            if length<0 or length>cap:return await reject(413,'Request too large / الطلب أكبر من المسموح')
        except ValueError:return await reject(400,'Invalid length / طول غير صالح')
        total=0;deadline=self.clock()+body_timeout
        async def bounded_receive():
            nonlocal total
            remaining=deadline-self.clock()
            if remaining<=0:raise BodyDeadlineExceeded()
            try:message=await asyncio.wait_for(receive(),remaining)
            except asyncio.TimeoutError:raise BodyDeadlineExceeded() from None
            if message['type']=='http.request':
                total+=len(message.get('body',b''))
                if total>cap:raise BodyLimitExceeded()
            return message
        started=False
        async def secure_send(message):
            nonlocal started
            if message['type']=='http.response.start':
                started=True;values=list(message.get('headers',[]));names={name.lower() for name,_ in values}
                values.extend((name,value) for name,value in [(b'cache-control',b'no-store'),(b'x-content-type-options',b'nosniff'),(b'referrer-policy',b'no-referrer')] if name not in names)
                message={**message,'headers':values}
            await send(message)
        try:
            if path in HEAVY_UPLOAD_PATHS and scope['method'] == 'POST':
                # Acquire before multipart parsing. The upload and its existing bounded
                # scanner share one gate; nested per-thread acquisition is avoided.
                with MachineGate():
                    await self.app(scope,bounded_receive,secure_send)
            else:
                await self.app(scope,bounded_receive,secure_send)
        except ResourceUnavailable as error:
            if not started:
                await JSONResponse({'detail': error.detail}, status_code=503,
                                   headers={'Cache-Control': 'no-store', 'Retry-After': '5'})(scope, receive, send)
            else:
                raise
        except BodyLimitExceeded:
            if not started:await reject(413,'Request too large / الطلب أكبر من المسموح')
            else:raise
        except BodyDeadlineExceeded:
            if not started:await reject(408,'Upload timed out / انتهت مهلة رفع البيانات')
            else:raise
        except Exception as error:
            # Uvicorn must not receive raw parser/provider exception messages or tracebacks.
            operation = '/internal/jobs/v1/{job}' if path.startswith('/internal/jobs/v1/') else path
            _log_request_failure(request_id,scope.get('method',''),operation,type(error).__name__,peer,self.secret())
            if not started:await reject(503,'Analysis unavailable / التحليل غير متاح')
