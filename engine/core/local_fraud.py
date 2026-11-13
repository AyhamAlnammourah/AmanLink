"""Local topic/request packs. A topic is context, never an identity or fraud claim."""
import hashlib
import json
from pathlib import Path
import re
from core.message_normalization import normalize_with_spans, original_span

ROOT=Path(__file__).resolve().parents[1]/'data'/'local_packs'
PACKS=('parcel','bank_wallet','telecom','government','prizes','jobs')
NEGATION=re.compile(r"(?<!\w)(?:never|don't|do not|not to|لا|مش|اوعى|اياك)(?!\w)[^.!?؟;\n]{0,60}$",re.I)
STATEMENT_CONTEXT=re.compile(r'(?<!\w)(?:we|i|they)\s+(?:will|have|already)\s*$',re.I)

def evaluate_packs(text,root=ROOT):
    normalized,mapping=normalize_with_spans(text)
    signals=[]; sectors=set(); digest=hashlib.sha256()
    try:
        for name in PACKS:
            raw=(root/(name+'.json')).read_bytes()
            if len(raw)>16000: raise ValueError()
            config=json.loads(raw);digest.update(name.encode()+b'\0'+raw)
            if config['id']!=name or config['schema_version']!=1 or config['sector'] not in ('bank','government','telecom','delivery','other'): raise ValueError()
            for rule in config['rules']:
                if rule['severity'] not in ('potential_threat','use_caution') or type(rule['weight']) is not int or not 0<=rule['weight']<=20: raise ValueError()
                if any(not rule['explanation'].get(lang) for lang in ('ar','en')): raise ValueError()
                re.compile(rule['pattern'])
            if not re.search(config['topic_pattern'],normalized,re.I): continue
            sectors.add(config['sector'])
            for rule in config['rules']:
                for match in re.finditer(rule['pattern'],normalized,re.I):
                    prefix=normalized[max(0,match.start()-80):match.start()]
                    if NEGATION.search(prefix) or STATEMENT_CONTEXT.search(prefix): continue
                    start,end=original_span(text,mapping,match.start(),match.end())
                    signals.append({'signal':'local_'+name+'_'+rule['id'],'kind':'local_pack','stage':'action','pack':name,'weight':rule['weight'],
                        'severity':rule['severity'],'start':start,'end':end,'quote':text[start:end],
                        'label':'Local contextual warning','label_ar':'تحذير سياقي محلي','explanation':rule['explanation'],
                        'source':'Local anti-fraud pack '+name+'/v1','origin':'Local anti-fraud pack '+name+'/v1'})
                    break
        return {'status':'ok','sectors':sorted(sectors),'signals':signals,'rules_sha256':digest.hexdigest()}
    except (OSError,ValueError,KeyError,TypeError,re.error):
        return {'status':'inconclusive','sectors':[],'signals':[],'rules_sha256':None}
