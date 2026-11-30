"""Bounded first-party DNS/HTTPS HEAD maintenance. No response bodies or private IPs."""
import hashlib
import http.client
import ipaddress
import socket
import ssl
import re
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit, urljoin
import dns.resolver
from core.public_http import resolve_public as safe_resolve_public
from core.resource_limits import worker_environment


def run_health_check(domain,allowed,timeout=24):
    """Kill stalled native DNS/TLS/header reads, including slow trickling headers."""
    try:
        worker=Path(__file__).resolve().parents[1]/'tools'/'directory_health_worker.py'
        result=subprocess.run([sys.executable,'-I','-B',str(worker)],input=json.dumps({'domain':domain,'allowed':allowed}).encode(),
            stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=timeout,env=worker_environment(),
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if result.returncode or len(result.stdout)>16000: raise ValueError()
        data=json.loads(result.stdout)
        if not isinstance(data,dict) or data.get('status') not in ('ok','review'): raise ValueError()
        return data
    except subprocess.TimeoutExpired:
        return {'status':'review','reason':'timeout','hosts':[],'http_status':0}
    except (ValueError,OSError):
        return {'status':'review','reason':'unavailable','hosts':[],'http_status':0}


def resolve_public(host):
    try:return safe_resolve_public(host)
    except ValueError:raise ValueError('blocked_address') from None


def head(url, addresses):
    parsed=urlsplit(url)
    connection=http.client.HTTPSConnection(parsed.hostname,443,timeout=4,context=ssl.create_default_context())
    connection._create_connection=lambda address,timeout=4,source_address=None: socket.create_connection((addresses[0],443),timeout,source_address)
    try:
        connection.request('HEAD',(parsed.path or '/')+('?' + parsed.query if parsed.query else ''),headers={'User-Agent':'AmanLink-Directory-Health/1.0'})
        response=connection.getresponse()
        return response.status,response.getheader('Location')
    finally: connection.close()


def check_domain(domain,allowed):
    hosts=[]; paths=[]; status=0
    try:
        if not allowed or domain not in allowed or any(not re.fullmatch(r'(?:[a-z0-9-]+\.)+[a-z0-9-]+',item) or len(item)>253 for item in allowed): raise ValueError('invalid')
        url='https://'+domain+'/'
        for _ in range(4):
            parsed=urlsplit(url); host=(parsed.hostname or '').lower()
            if parsed.scheme!='https' or parsed.port not in (None,443) or parsed.username or parsed.password: raise ValueError('redirect_changed')
            if not any(host==item or host=='www.'+item for item in allowed): raise ValueError('redirect_changed')
            hosts.append(host)
            paths.append(host+(parsed.path or '/'))
            addresses=resolve_public(host)
            status,location=head(url,addresses)
            if status in (301,302,303,307,308) and location:
                url=urljoin(url,location); continue
            if not 200<=status<300: raise ValueError('http_error')
            return {'status':'ok','reason':'resolved','hosts':hosts,'http_status':status,'path_sha256':hashlib.sha256('\n'.join(paths).encode()).hexdigest()}
        raise ValueError('redirect_changed')
    except ValueError as error:
        reason=str(error) if str(error) in ('invalid','redirect_changed','http_error','blocked_address','dns_unavailable') else 'invalid'
    except (TimeoutError,socket.timeout): reason='timeout'
    except dns.exception.DNSException: reason='dns_unavailable'
    except (ssl.SSLError,http.client.HTTPException): reason='http_error'
    except OSError: reason='unavailable'
    return {'status':'review','reason':reason,'hosts':hosts,'http_status':status}
