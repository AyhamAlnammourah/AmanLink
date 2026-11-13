"""Directory-only matching, no network, no claim of sender/ownership verification."""
import re
import idna
from core.link_identity import entity_context, skeleton, edit_distance
from core.link_scanner import _extract_domain


def match_domain(domain, entities=None):
    try:
        host=idna.encode(domain.rstrip('.'), uts46=True).decode('ascii').lower()
        if len(host)>253 or not re.fullmatch(r'(?:[a-z0-9-]+\.)+[a-z0-9-]+',host): raise ValueError()
    except (ValueError,idna.IDNAError): return {'status':'inconclusive','match':None,'matches':[]}
    context=entity_context.get()
    if entities is None:
        if not context or context.get('status')!='available': return {'status':'unavailable','match':None,'matches':[]}
        entities=context['entities']
    def parts(value):
        parsed=_extract_domain(value)
        return (parsed.domain, '.'.join(x for x in (parsed.domain,parsed.suffix) if x)) if parsed.suffix else (value.rsplit('.',1)[0].rsplit('.',1)[-1],'.'.join(value.split('.')[-2:]))
    label,registered=parts(host)
    exact,similar=[],[]
    for entity in entities:
        for official in entity['official_domains']:
            if host==official:
                exact.append({'name':entity['name'],'domain':official,'reason':'listed_hostname','source':entity['source']}); continue
            if host.endswith('.'+official): continue
            official_label,official_registered=parts(official)
            reason=None
            if skeleton(idna.decode(registered))==skeleton(idna.decode(official_registered)):
                reason='homoglyph'
            elif len(official_label)>=5 and abs(len(label)-len(official_label))<=1 and 0<edit_distance(label,official_label)<=1:
                reason='edit_distance'
            elif label==official_label and registered!=official_registered:
                reason='brand_other_domain'
            elif host!=registered:
                subdomain=host[:-len(registered)].rstrip('.')
                aliases={official_label,*entity.get('aliases',[])}
                if any(len(alias)>=3 and re.search(r'(?<![\w])'+re.escape(alias)+r'(?![\w])',subdomain,re.I) for alias in aliases): reason='brand_in_subdomain'
            if reason: similar.append({'name':entity['name'],'domain':official,'reason':reason,'source':entity['source']})
    return {'status':'ok','match':'exact' if exact else 'lookalike' if similar else 'none','matches':(exact or similar)[:10],
        'coverage_limited':bool(context and context.get('coverage_limited')),
        'explanation':{'ar':'التشابه إشارة للمراجعة والمطابقة ليست ضمانًا للأمان.','en':'Resemblance needs review; a match is only partial reassurance, not a safety guarantee.'}}
