"""Trusted request-only maintenance worker. No credentials, bodies or URL logs."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core.directory_health import check_domain
try:
    data=json.loads(sys.stdin.buffer.read(8192))
    result=check_domain(data['domain'],data['allowed'])
except Exception:
    result={'status':'review','reason':'unavailable','hosts':[],'http_status':0}
sys.stdout.write(json.dumps(result))
