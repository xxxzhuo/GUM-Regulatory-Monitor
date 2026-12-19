"""One public record per request. Keep application policy out of the prompt."""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import hashlib
import json
import re

BASE = Path(__file__).parent
# Pinned GUM v1.0. An intentional revision requires reviewing the digest and
# matching exports. Routing instructions are application policy, never model input.
SPEC_SHA256 = '545687a2b667beb1d1aac5e43b8ef73d882ac197b36304337788790f2b4b455b'
def fixed_context(spec):
    spec = spec.replace(chr(13)+chr(10), chr(10)).strip()
    if hashlib.sha256(spec.encode('utf8')).hexdigest() != SPEC_SHA256:
        raise ValueError('GUM prompt integrity check failed. Restore the approved v1.0 analysis_contract.txt.')
    system, user = spec.split('SYSTEM MESSAGE',1)[1].split('USER MESSAGE',1)
    return system.strip(), user.split('INPUT FIELDS',1)[0].strip()

SYSTEM, USER = fixed_context((BASE / 'analysis_contract.txt').read_text('utf-8-sig'))
VERSION = hashlib.sha256((SYSTEM+'\n'+USER).encode()).hexdigest()[:12]
HKT = timezone(timedelta(hours=8))
TEAMS = ('Consultants','Compliance','Management','Marketing & Research')
LINES = ('MPF','ORSO','Insurance & Benefits','Macau')
META = ('regulator','title','url','published_date')
ARRAYS = ('affected_parties','business_lines','dates','obligations','evidence','actions')
NULLS = ('relevance','status','summary','business_implication','impact','reason','timing')


def record(x):
    body = x.get('body') or ''
    attachments = []
    for item in x.get('attachments',[]) or []:
        pages = [{'page':p['page'],'text':p['text']} for p in item.get('pages',[])]
        attachments.append({'url':item['url'],'pages':pages})
    return dict(as_of_hkt=datetime.now(HKT).date().isoformat(),regulator=x.get('reg'),
                title=x['title'],url=x.get('url'),published_date=None if x.get('source')=='Email date' else x.get('day'),
                body=body,extraction_status=x.get('extraction_status') or ('readable' if body.strip() else 'title_only'),
                missing_essential_annex=bool(x.get('missing_essential_annex')),attachments=attachments)


def missing(r):
    if not r['body'].strip() or r['extraction_status'] in ('title_only','unreadable','failed','missing','error') or not any(c.isalnum() for c in r['body']):
        return 'Readable source text required. Check the original publication.'
    if r['missing_essential_annex']:
        return 'An essential annex is missing. Obtain it before assessment.'


def pending(r,note):
    return {**{k:r[k] for k in META},**{k:[] for k in ARRAYS},**dict.fromkeys(NULLS),
            'decision':'pending_source','review_required':True,'review_note':note}


def request_text(r):
    return USER.replace('{{PUBLIC_NOTICE_JSON}}',json.dumps(r,ensure_ascii=False))


def require(ok,label):
    if not ok:raise ValueError('Invalid brief: '+label)


def text(v):
    return isinstance(v,str) and bool(v.strip())


def check(r,o):
    if missing(r):return pending(r,missing(r))
    require(isinstance(o,dict),'object')
    if o.get('decision')=='pending_source':
        return pending(r,o.get('review_note') if text(o.get('review_note')) else 'Verify source completeness.')
    keys=(*ARRAYS,*NULLS,'decision','review_required','review_note')
    require(all(k in o for k in keys),'missing fields')
    out={**{k:r[k] for k in META},**{k:o[k] for k in keys}}
    require(all(isinstance(out[k],list) for k in ARRAYS),'arrays')
    require(all(text(t) for t in out['affected_parties']),'parties')
    require(all(t in LINES for t in out['business_lines']),'business lines')
    require(type(out['review_required']) is bool,'review flag')
    require(all(out[k] is None or text(out[k]) for k in ('summary','business_implication','status','reason','review_note')),'text')
    require(out['relevance'] is None or type(out['relevance']) is bool,'relevance')
    require(out['impact'] in (None,'High','Medium','Low'),'impact')
    decision=out['decision']
    require(decision in ('include','archive','needs_review'),'decision')
    if decision=='archive':
        require(text(out['reason']),'exclusion reason')
        out.update(impact=None,relevance=False,actions=[])
    elif decision=='include':
        require(out['relevance'] is True and out['impact'] and out['summary'] and out['reason']
                and out['business_implication'] and out['business_lines'],'incomplete inclusion')
    else:
        require(text(out['review_note']),'scope question')
    require(len(out['actions'])<=3,'action limit')
    for a in out['actions']:
        require(isinstance(a,dict) and a.get('owner') in TEAMS and text(a.get('recommendation')),'action')
    evidence={}
    docs={a['url']:a['pages'] for a in r['attachments']}
    docs[r['url']]=[dict(page=None,text=r['body'])]
    for e in out['evidence']:
        require(isinstance(e,dict) and text(e.get('id')) and e['id'] not in evidence,'evidence ID')
        url,q=e.get('source_url'),e.get('quote')
        require(text(url) and url in docs and text(q),'source URL or quote')
        matches=[p for p in docs[url] if q in p['text']]
        require(matches,'quote not found')
        # Preserve verified page numbers only; plain extracted text has no page map.
        loc=e.get('locator')
        if len(matches)==1 and matches[0]['page'] is not None:
            e['locator']='Page '+str(matches[0]['page'])
        elif not text(loc) or not any(loc in p['text'] for p in matches):
            e['locator']=None
        evidence[e['id']]=q
    for item in out['dates']+out['obligations']:
        require(isinstance(item,dict) and text(item.get('evidence_id')) and item['evidence_id'] in evidence,'unsupported assertion')
    for item in out['obligations']:
        require(text(item.get('party')) and text(item.get('requirement')),'obligation')
    deadlines=[]
    checked=[]
    for item in out['dates']:
        require(item.get('type') in ('effective','compliance','consultation_close') and 'date' in item,'date type')
        quote=evidence[item['evidence_id']]
        if item['type']!='effective':
            if re.search(r'\benrol(?:ment)? form\b|\bregister for (?:the |a )?(?:seminar|webinar|training)',quote,re.I):
                out['review_required']=True
                out['review_note']='Check the event invitation. Registration is not a regulatory response deadline.'
                continue
            if re.search(r'\b(?:starting on|commencing on|with effect from)\b',quote,re.I) and not re.search(r'\b(?:by|deadline|before|no later than)\b',quote,re.I):
                item['type']='effective'
                out['review_required']=True
                out['review_note']='Confirm the start date. An opening date is not a response deadline.'
        checked.append(item)
        if item['date'] is None:continue
        require(text(item['date']) and re.fullmatch(r'\d{4}-\d{2}-\d{2}',item['date']),'ISO date')
        day=date.fromisoformat(item['date'])
        normalized=re.sub(r'\s+',' ',quote.lower().replace(',','').replace('.',''))
        supported=any(token in normalized for token in (
            day.isoformat(),day.strftime('%d/%m/%Y'),f'{day.year}年{day.month}月{day.day}日',
            *(fmt.lower() for m in (day.strftime('%B'),day.strftime('%b'))
              for fmt in (f'{day.day} {m} {day.year}',f'{m} {day.day} {day.year}'))))
        if not supported:
            item['date']=None
            out['review_required']=True
            out['review_note']=out['review_note'] or 'Check date wording against the original evidence.'
            continue
        if item['type']!='effective':deadlines.append(day)
    out['dates']=checked
    today=date.fromisoformat(r['as_of_hkt'])
    future=[d for d in deadlines if d>=today]
    out['timing']=('urgent' if (min(future)-today).days<=7 else 'routine') if future else ('elapsed' if deadlines else 'unknown')
    if sum(x['type']=='effective' for x in out['dates'])>1:
        out['review_required']=True
        out['review_note']=out['review_note'] or 'Verify effective dates separately from eligibility cutoffs.'
    if decision=='needs_review' or out['impact']=='High' or out['timing'] in ('urgent','elapsed') or out['relevance'] is None:
        out['review_required']=True
    return out


def route(o):
    if o['decision']=='pending_source':return 'Manual source review · same working day'
    if o['decision']=='archive':return 'Archive · sample for quality review'
    if o['decision']=='needs_review' or o['impact']=='High' or o['timing']=='urgent':
        return 'Compliance and service lead · within 15 minutes of detection'
    if o['timing']=='elapsed':return 'Compliance · check elapsed deadline'
    if o['impact']=='Medium':return 'Daily digest · next 09:00 HKT'
    if o['impact']=='Low':return 'Weekly digest · Monday 09:00 HKT'
    return 'Compliance · check scope'


def display(r,o,model):
    """Map validated v1 results onto the existing review UI without inventing a rating."""
    actions=o['actions']
    evidence=o['evidence']
    def dates(kind):
        return ', '.join(d['date'] for d in o['dates'] if d['date'] and (d['type']=='effective')==kind)
    return dict(brief=o,decision=o['decision'],routing=route(o),prompt_id=VERSION,as_of=r['as_of_hkt'],
                engine=model,level=o['impact'],line=' / '.join(o['business_lines']),
                summary=o['summary'],reason=o['reason'],event=dates(True),deadline=dates(False),
                owner=', '.join(dict.fromkeys(a['owner'] for a in actions)),
                action=' '.join(a['recommendation'] for a in actions),
                quote=evidence[0]['quote'] if evidence else '',basis='Title' if not r['body'] else 'Body',
                routes=list(dict.fromkeys(a['owner'] for a in actions)),
                relevance={True:'Relevant',False:'Irrelevant',None:'Unclear'}[o['relevance']],
                urgency={'urgent':'High','routine':'Low'}.get(o['timing'],'Unclear'))
