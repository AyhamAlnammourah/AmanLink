"""Questionnaire-only risk guidance: no caller data, recordings or external checks."""
import json
from pathlib import Path
from core.models import build_response,ThreatLevel

def analyze_call(sector,asks,pressure,money_lost=False):
    evidence=[]
    try:
        config=json.loads((Path(__file__).resolve().parents[1]/'data'/'vishing_rules.json').read_text(encoding='utf-8'))
        if config.get('schema_version')!=1: raise ValueError()
        if sector not in ('bank','government','telecom','delivery','payment','other','unknown') or not asks or len(asks)>10: raise ValueError()
        if any(value not in ('otp','cvv','password','card_data','remote_access','transfer','fee','none','unknown') for value in asks) or pressure not in ('urgent','threat','secrecy','none','unknown'): raise ValueError()
        thresholds=config['thresholds']
        if not 0<thresholds['use_caution']<thresholds['potential_threat']: raise ValueError()
        weights=config['weights']
        if any(type(weight) is not int or not 0<=weight<=20 for weight in weights.values()): raise ValueError()
        score=0
        for value in set(asks) | ({pressure} if pressure not in ('none','unknown') else set()):
            if value not in weights: continue
            score+=weights[value]
            evidence.append({'signal':'call_'+value,'weight':weights[value],'source':config['source'],
                'explanation':{'en':'You reported a request or pressure involving '+config['labels'][value]['en']+'. The caller identity was not verified.',
                    'ar':'أبلغت عن '+config['labels'][value]['ar']+'؛ لم تُتحقق هوية المتصل.'}})
        incomplete='unknown' in asks or pressure=='unknown' or ('none' in asks and len(set(asks))>1)
        if money_lost:
            evidence.append({'signal':'reported_money_loss','weight':0,'source':'Questionnaire answer',
                'explanation':{'en':'You reported money already lost or transferred; contact the bank first. This does not prove fraud.',
                    'ar':'أبلغت عن خسارة مال أو تحويله بالفعل؛ تواصل مع البنك أولًا. لا يثبت ذلك الاحتيال.'}})
        level='potential_threat' if score>=thresholds['potential_threat'] else 'use_caution' if score>=thresholds['use_caution'] or incomplete or money_lost else 'no_warning'
        if not evidence: evidence=[{'signal':'questionnaire_scope','source':'Local questionnaire',
            'explanation':{'en':'Some answers are unknown; the assessment is incomplete.' if incomplete else 'No configured high-risk request was reported; answers do not verify a caller.',
                'ar':'بعض الإجابات غير معروفة؛ التقييم غير مكتمل.' if incomplete else 'لم يُبلغ عن طلب عالي الخطورة وفق القواعد؛ لا تتحقق هوية المتصل بهذه الإجابات.'}}]
        status='inconclusive' if incomplete else 'ok'
    except (OSError,ValueError,KeyError,TypeError):
        level='use_caution';status='inconclusive';score=None
        evidence=[{'signal':'call_rules_unavailable','source':'Local questionnaire availability','explanation':{'en':'Call assessment is unavailable or incomplete.','ar':'تقييم المكالمة غير متاح أو غير مكتمل.'}}]
    en='Call guidance is based only on your answers; the caller identity was not verified.'
    ar='يعتمد إرشاد المكالمة على إجاباتك فقط؛ لم تُتحقق هوية المتصل.'
    result=build_response('vishing',ThreatLevel(level),en,details={'analysis_status':status,'entity_sector':sector,
        'score':score,'money_lost':bool(money_lost),'external_apis_used':[]})
    result.update(summary_ar=ar,evidence=evidence)
    result['indicators']=[{**item,'label':item['signal'],'detail':item['explanation']['en'],'severity':level} for item in evidence]
    return result
