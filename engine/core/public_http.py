"""Public-only, DNS-pinned HTTP transports. Never disable TLS verification."""
import asyncio
import ipaddress
import logging
import time
import httpx
import dns.resolver

_TRANSITION = tuple(ipaddress.ip_network(n) for n in ('2002::/16','2001::/32','64:ff9b::/96','64:ff9b:1::/48','fec0::/10'))

def is_public(value):
    try:
        ip=ipaddress.ip_address(value)
        return ip.is_global and not ip.is_multicast and not ip.is_reserved and not any(ip in n for n in _TRANSITION if ip.version==n.version)
    except ValueError:
        return False

def resolve_public(host):
    try:
        ip=ipaddress.ip_address(host)
    except ValueError:
        resolver=dns.resolver.Resolver();resolver.timeout=2;resolver.lifetime=3
        addresses=[]
        deadline=time.monotonic()+3
        for kind in ('A','AAAA'):
            try:addresses.extend(str(v) for v in resolver.resolve(host,kind,lifetime=max(.05,deadline-time.monotonic())))
            except dns.resolver.NoAnswer:pass
        if not addresses or any(not is_public(v) for v in addresses):raise ValueError('blocked_destination')
        return addresses
    if not is_public(str(ip)):raise ValueError('blocked_destination')
    return [str(ip)]

def _validate(request):
    url=request.url
    if url.scheme!='https' or not url.host or url.port not in (None,443) or url.username or url.password:
        raise httpx.ConnectError('Blocked outbound destination',request=request)

def _pin(request,addresses):
    # httpcore's SNI override preserves hostname certificate validation for the original host.
    headers = request.headers.copy()
    headers['Host'] = request.url.netloc.decode('ascii')
    headers['Connection'] = 'close'
    headers['Accept-Encoding'] = 'identity'
    return httpx.Request(request.method,request.url.copy_with(host=addresses[0]),headers=headers,stream=request.stream,
        extensions={**request.extensions,'sni_hostname':request.url.raw_host.decode('ascii')})

class PublicHTTPTransport(httpx.HTTPTransport):
    def __init__(self):
        # The pool sees only the pinned IP. Never reuse this connection for a
        # later request whose original hostname could have a different identity.
        super().__init__(http2=False, trust_env=False, limits=httpx.Limits(max_connections=8, max_keepalive_connections=0))

    def handle_request(self,request):
        _validate(request)
        try:addresses=resolve_public(request.url.host)
        except (ValueError,dns.exception.DNSException):raise httpx.ConnectError('Public DNS unavailable',request=request) from None
        return super().handle_request(_pin(request,addresses))

class PublicAsyncHTTPTransport(httpx.AsyncHTTPTransport):
    def __init__(self):
        super().__init__(http2=False, trust_env=False, limits=httpx.Limits(max_connections=8, max_keepalive_connections=0))

    async def handle_async_request(self,request):
        _validate(request)
        try:addresses=await asyncio.to_thread(resolve_public,request.url.host)
        except (ValueError,dns.exception.DNSException):raise httpx.ConnectError('Public DNS unavailable',request=request) from None
        return await super().handle_async_request(_pin(request,addresses))

class NoTransportLogs(logging.Filter):
    def filter(self,record):return False

def protect_transport_logs():
    # HTTPX logs request URLs; httpcore debug includes headers. No payload-based redaction heuristics.
    guard=NoTransportLogs()
    for name in set(logging.root.manager.loggerDict)|{'httpx','httpcore','uvicorn.access','httpcore.connection','httpcore.http11','httpcore.http2','httpcore.proxy'}:
        if name=='httpx' or name=='uvicorn.access' or name.startswith('httpcore'):
            logging.getLogger(name).addFilter(guard)
