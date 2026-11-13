"""Partitioned local-rule evaluation. No persisted inputs, training or provider calls."""
import hashlib
import json
import re
from core.evaluation import binary_metrics
from core.sms_scanner import scan_sms
from core.link_scanner import scan_link
from core.message_analyzer import analyze_message,URLS
from core.provenance import analysis_provenance

VERDICTS=('potential_threat','use_caution','no_warning')
SCANNERS=('sms','link','message')
LANGUAGES=('ar','en','mixed','und')
KINDS=('synthetic','real')

def language(text):
    text=URLS.sub(' ',text)
    ar=bool(re.search(r'[\u0621-\u064a]',text));en=bool(re.search('[A-Za-z]',text))
    return 'mixed' if ar and en else 'ar' if ar else 'en' if en else 'und'

def validate_samples(samples):
    if not isinstance(samples,list) or not 2<=len(samples)<=500:raise ValueError('invalid_dataset')
    seen=set();size=0
    for row in samples:
        if not isinstance(row,dict) or set(row)!={'text','url','label','source','kind'}:raise ValueError('invalid_columns')
        if any(not isinstance(row[k],str) for k in row):raise ValueError('invalid_fields')
        if any('\x00' in v for v in row.values()):raise ValueError('invalid_fields')
        if not (row['text'].strip() or row['url'].strip()) or len(row['text'])>10000 or len(row['url'])>2000 or not 1<=len(row['source'].strip())<=200:raise ValueError('invalid_fields')
        if row['label'] not in VERDICTS or row['kind'] not in KINDS:raise ValueError('invalid_labels')
        normalized=tuple(re.sub(r'\s+',' ',row[k].strip()).casefold() for k in ('text','url'))
        if normalized in seen:raise ValueError('duplicate_inputs')
        seen.add(normalized);size+=sum(len(v.encode('utf-8')) for v in row.values())
    if size>1024*1024:raise ValueError('dataset_too_large')

def measure(scanner,row):
    text=row['text'].strip();url=row['url'].strip()
    if (scanner=='sms' and not text) or (scanner=='link' and not url):return None,'not_applicable'
    combined=text+('\n'+url if url else '')
    if scanner=='message' and len(combined)>10000:return None,'unavailable'
    try:
        result=scan_sms(text) if scanner=='sms' else scan_link(url) if scanner=='link' else analyze_message(combined,source='other')
        details=result.get('details',{})
        if details.get('analysis_status') in ('inconclusive','unavailable','partial') or details.get('input_valid') is False or details.get('verdict_available') is False:return None,'unavailable'
        verdict=result.get('threat_level')
        return (verdict,'ok') if verdict in VERDICTS else (None,'unavailable')
    except Exception:return None,'unavailable'

def evaluate_v2(samples):
    validate_samples(samples);rows=[]
    for index,row in enumerate(samples,1):
        for scanner in SCANNERS:
            predicted,status=measure(scanner,row)
            rows.append({'row':index,'scanner':scanner,'kind':row['kind'],'language':language(row['text']),
                'expected':row['label'],'predicted':predicted,'status':status})
    groups={}
    for kind in KINDS:
        groups[kind]={}
        for scanner in SCANNERS:
            groups[kind][scanner]={}
            for lang in LANGUAGES:
                members=[r for r in rows if r['kind']==kind and r['scanner']==scanner and r['language']==lang]
                scored=[r for r in members if r['status']=='ok']
                groups[kind][scanner][lang]={'count':len(members),'scored':len(scored),
                    'unavailable':sum(r['status']=='unavailable' for r in members),'not_applicable':sum(r['status']=='not_applicable' for r in members),
                    'verdicts':{v:{'support':sum(r['expected']==v for r in scored),**binary_metrics([r['expected']==v for r in scored],[r['predicted']==v for r in scored])} for v in VERDICTS}}
    canonical=sorted(samples,key=lambda r:json.dumps(r,sort_keys=True,ensure_ascii=False))
    return {'format':'amanlink-evaluation-v2','sample_count':len(samples),'source_count':len({r['source'] for r in samples}),
        'dataset_sha256':hashlib.sha256(json.dumps(canonical,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest(),
        'rules_sha256':analysis_provenance()['rules_sha256'],'groups':groups,'rows':rows,'external_apis_used':[]}
