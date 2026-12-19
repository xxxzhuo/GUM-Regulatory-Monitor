import numpy as np, onnxruntime as ort
from tokenizers import Tokenizer
import hashlib,threading
from sources import *
from dotenv import dotenv_values
lines=['MPF','ORSO','Insurance & benefits','Macau']
levels=['High','Medium','Low']
profiles=[
('Plan transfers','MPF employee transfer rights, employer contribution and eligibility for retirement savings','Pension Consulting','Verify eligibility rules before updating employer FAQs.'),
('Audit duties','Statutory audit obligations of occupational retirement scheme administrators and employers','ORSO Consulting','Check the audit calendar and evidence of auditor appointment.'),
('Advice controls','Discipline, misconduct or unregistered marketing by pension or insurance intermediaries','Compliance','Review adviser permissions and training records.'),
('Insurance pricing','Health and group insurance benefit terms, premium financing, levy or fee changes','Benefits','Check relevant policy terms before changing renewal assumptions.'),
('Client protection','Protection of client information, fraud, data breaches and financial crime controls','Compliance & IT','Confirm the affected entity and review escalation procedures.'),
('Fund oversight','Investment funds liquidity risk and product exposure in pension portfolios','Investment Research','Confirm any exposure through trustees before changing recommendations.'),
('Member services','Member account information, withdrawal applications and updates to the eMPF platform','Member Services','Check member instructions and workshop materials.'),
('Market information','Official economic statistics, speeches, surveys, conferences or corporate appointments','Research','File for reference and check for attached requirements.')]
model_path=BASE/'model/m1.onnx'
assert hashlib.sha256(model_path.read_bytes()).hexdigest()=='afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1'
opt=ort.SessionOptions()
opt.intra_op_num_threads=3
session=ort.InferenceSession(str(model_path),opt,providers=['CPUExecutionProvider'])
tok=Tokenizer.from_file(str(BASE/'model/token1.json'))
tok.enable_padding()
tok.enable_truncation(max_length=128)
def embed(text):
    batch=tok.encode_batch(text)
    v=np.array([b.ids for b in batch],dtype=np.int64)
    mask=np.array([b.attention_mask for b in batch],dtype=np.int64)
    out=session.run(None,dict(input_ids=v,attention_mask=mask,token_type_ids=np.zeros_like(v)))[0]
    out=(out*mask[:,:,None]).sum(axis=1)
    return out/np.maximum(1e-8,np.linalg.norm(out,axis=1,keepdims=True))
reference=embed([p[1] for p in profiles])
editorial=json.loads((BASE/'editorial.json').read_text('utf8'))
def local(x):
    t,r,u,b=x['title'],x['reg'],x['url'],x['body']
    line,level,s,a=classify(r,t,u)
    if re.search('webinar|article iv consultation',t,re.I) and not re.search('deadline|must ',t,re.I):level='Low'
    if 'account information enquiry' in t.lower():level='Medium'
    chunks=[q.strip() for q in re.split(r'(?<=[.!?])\s+',b) if 45<len(q.strip())<470][:18]
    vec=embed([t]+chunks)
    score=reference@vec[0]
    idx=int(score.argmax())
    for pat,n in [('anti-money|fatf|data breaches|fraud',4),('unregistered|intermediary for nine months',2),('mental health|premium levy|premium financing',3),('account information|early withdrawal',6),('statutory audit',1)]:
        if re.search(pat,t,re.I):
            idx=n
            break
    topic,_,owner,act=profiles[idx]
    quote=t
    if chunks:
        ranks=vec[1:]@(.58*vec[0]+.42*reference[idx])
        quote=chunks[int(ranks.argmax())]
    if level=='Low':owner='Research'
    if r=='AMCM':owner='Macau desk'
    if level=='High':owner='Compliance / '+line
    if s.startswith(r+' published') or s.startswith('IA listed') or not s:
        s=quote if chunks else t
    if level=='Low':
        a='No direct change to advisory procedures identified in the title. Retain for sampling.'
    elif r=='IA' or 'Scope uncertain' in a:
        a=act
    if r=='IA' and 'mental health' in t: a='Review group health exclusions and the employee FAQ. A thematic study alone does not change coverage.'
    if r=='IA' and 'premium financing' in t.lower():a='Check whether premium financing risk disclosures apply to the advice offered.'
    if u.endswith('/20261125') and r=='MPFA':a='Confirm eligibility before the 21 December 2026 rollout. Verify the 1 May 2025 employment cutoff before revising seminar slides.'
    if 'data breaches' in t.lower():a='Check entity scope and client incident procedures. Escalate suspected breaches to Compliance immediately.'
    if 'account information enquiry' in t.lower():a='A new enquiry service changes support steps. Refresh the workshop and helpdesk walkthrough.'
    if 'premium levy' in t.lower():a='The proposal could affect renewal costs. Monitor the decision before changing quotes.'
    if r=='IA' and 'anti-money' in t.lower():a='Enforcement signals possible control gaps. Review screening and escalation procedures with Compliance.'
    if 'webinar' in t.lower() and level=='Low':s='The SFC shares training on financial crime controls.' if 'money laundering' in t.lower() else t
    event=''
    deadline='Unverified'
    basis='Body' if chunks else 'Title'
    engine='MiniLM + rules'
    n=editorial.get(u,{})
    if n and b and n.get('hash') and n['hash']!=hashlib.sha256(b.encode()).hexdigest():
        s='The source text has changed. Verify the revised wording before relying on prior guidance.'
        a='Compare the current document with the earlier version and check dates and scope.'
        if level=='Low':level='Medium'
        owner='Compliance'
    if n.get('title')==t and (not b or n.get('hash')==hashlib.sha256(b.encode()).hexdigest()):
        s=n['summary']
        a=n.get('action',a)
        event=n.get('event','')
        deadline=n.get('deadline',deadline)
        engine+=' · curated draft'
        if n.get('quote'):
            quote=n['quote']
            basis='Body' if b else 'Saved excerpt'
    if r=='SFC' and level=='Low':
        owner='Compliance'
        a='Check licence scope and underlying fund exposure before archiving. A title alone may omit an indirect duty.'
    return dict(event=event,line=line.split(' ·')[0],level=level,summary=s,action=a,owner=owner,quote=quote,topic=topic,engine=engine,deadline=deadline,basis=basis)
defaults=dict(provider='local',base='https://api.openai.com/v1',model='',keyEnv='GUM_MODEL_KEY',timeout=60)
def config():
    fp=BASE/'data/config.json'
    return json.loads(fp.read_text('utf8')) if fp.exists() else defaults.copy()
def key(c):
    name=c['keyEnv']
    if name not in ('GUM_MODEL_KEY','OPENAI_API_KEY','DEEPSEEK_API_KEY'):raise ValueError('Unknown credential slot')
    local=BASE.parent/'Private'/'gateway.dpapi'
    env=dotenv_values(BASE/'.env')
    if name=='GUM_MODEL_KEY' and local.is_file() and c['provider']=='openai' and c['base'].rstrip('/')=='https://newapi.huizhitv.com/v1' and os.name=='nt':
        import ctypes as ct
        class Blob(ct.Structure):
            _fields_=[('count',ct.c_uint32),('ptr',ct.c_void_p)]
        data=local.read_bytes()
        src=Blob(len(data),ct.cast(ct.c_char_p(data),ct.c_void_p))
        dst=Blob()
        if not ct.windll.crypt32.CryptUnprotectData(ct.byref(src),None,None,None,None,1,ct.byref(dst)):
            return None
        try:return ct.string_at(dst.ptr,dst.count).decode('utf8')
        finally:
            ct.memset(dst.ptr,0,dst.count)
            ct.windll.kernel32.LocalFree(ct.c_void_p(dst.ptr))
    return os.getenv(name) or env.get(name)
def validate_config(c):
    c={k:c[k] for k in defaults}
    if c['provider'] not in ['local','openai','ollama']:raise ValueError('Unknown provider')
    if c['provider']=='local':return c
    host=urlsplit(c['base'])
    if not host.hostname or host.username or host.password or host.query or host.fragment:raise ValueError('Invalid endpoint')
    if host.hostname not in ['127.0.0.1','localhost','::1']:
        if host.scheme!='https' or c['provider']=='ollama':raise ValueError('Use HTTPS or local Ollama')
        if host.hostname not in ['api.openai.com','api.deepseek.com',dotenv_values(BASE/'.env').get('ALLOWED_MODEL_HOST')]:raise ValueError('Set ALLOWED_MODEL_HOST in Platform/.env first')
    elif host.scheme not in ['http','https']:raise ValueError('HTTP(S) required')
    if not c['model'].strip() or not 5<=int(c['timeout'])<=180:raise ValueError('Model and timeout (5–180) required')
    key(c)
    return c
import brief_contract as contract

def call(c,prompt,system=None):
    c=validate_config(c)
    ollama=c['provider']=='ollama'
    headers={}
    if not ollama and key(c):
        hostname=urlsplit(c['base']).hostname
        if c['keyEnv']=='OPENAI_API_KEY' and hostname!='api.openai.com':raise ValueError('Select a dedicated credential for this host')
        if c['keyEnv']=='DEEPSEEK_API_KEY' and hostname!='api.deepseek.com':raise ValueError('Select a dedicated credential for this host')
        headers['Authorization']='Bearer '+key(c)
    if not ollama and not key(c) and urlsplit(c['base']).hostname not in ['localhost','127.0.0.1','::1']:raise ValueError('API key not configured')
    messages=([dict(role='system',content=system)] if system else [])+[dict(role='user',content=prompt)]
    data=dict(model=c['model'],messages=messages,stream=False)
    if ollama:
        # Reserve room for the chat template and response using a conservative byte budget.
        budget=sum(len(m['content'].encode('utf8')) for m in messages)+4608
        ctx=max(8192,1 << (budget-1).bit_length())
        if ctx>int(os.getenv('GUM_OLLAMA_MAX_CTX','65536')):
            raise ValueError('Full notice exceeds Ollama budget. Check model capacity and GUM_OLLAMA_MAX_CTX.')
        data.update(format='json',options={'temperature':0,'num_ctx':ctx})
    else:data.update(temperature=0)
    if not ollama and c['model'].lower().startswith('deepseek-v4'):
        data.update(thinking={'type':'disabled'},max_tokens=4096,response_format={'type':'json_object'})
    res=requests.post(c['base'].rstrip('/')+('/api/chat' if ollama else '/chat/completions'),headers=headers,json=data,timeout=int(c['timeout']),allow_redirects=False)
    if res.status_code!=200:raise ValueError('Model HTTP '+str(res.status_code))
    j=res.json()
    if (j.get('done_reason') if ollama else j['choices'][0].get('finish_reason'))=='length':
        raise ValueError('Model response truncated. Review manually or use a larger context.')
    return json.loads((j['message'] if ollama else j['choices'][0]['message'])['content'])
PROMPT=contract.SYSTEM
PROMPT_ID=contract.VERSION
TEAMS=('Consultants','Compliance','Management','Marketing & Research')
IMPACTS=('Direct Compliance','Client Compliance','Operational','Advisory','Communication','Research','No Material Impact','Unclear')
KINDS=('Mandatory Requirement','Regulatory Guideline','Consultation Paper','Circular','Enforcement','Market Statistics','Operational Update','Public Education','Administrative Notice','Other','Unclear')
def routes(o):
    if o['basis']=='Title':return ['Compliance']
    teams={k for k in TEAMS if o['teams'][k].lower()!='none'}
    if o['scope'] in ('Direct','Unclear') or o['urgency']=='High' or o['level']=='High':teams.add('Compliance')
    if o['level']=='High':teams.add('Management')
    if o['research'] in ('High','Medium') or 'Research' in o['impacts']:teams.add('Marketing & Research')
    if set(o['impacts']) & {'Client Compliance','Advisory','Communication'}:teams.add('Consultants')
    return [t for t in TEAMS if t in teams]

def calendar_check(draft,as_of):
    """Check explicit dated phrases without inventing years or response deadlines."""
    if not draft or draft.get('brief') or draft.get('basis')!='Body' or 'urgency' not in draft:return {}
    found=[]
    for field in ('deadline','event'):
        dates=re.findall(r'\b(?:\d{1,2} [A-Za-z]{3,9} \d{4}|\d{4}-\d{2}-\d{2})\b',draft.get(field,''))
        if len(dates)!=1:continue
        for fmt in ('%Y-%m-%d','%d %B %Y','%d %b %Y'):
            try:day=datetime.strptime(dates[0],fmt).date()
            except ValueError:continue
            found.append(((day-as_of).days,field,day))
            break
    future=sorted(x for x in found if x[0]>=0)
    if future and draft['relevance']!='Irrelevant':
        days,field,day=future[0]
        if days<=30:
            floor='High' if days<=7 else 'Medium'
            priority='High' if draft['urgency']=='High' else floor
            return dict(urgency=priority,note=f"{field.title()} · {day} · {days} days remaining. Verify applicability.")
    if found and not future and draft['urgency']=='High':
        return dict(urgency='Unclear',note='The extracted dates have passed. Check for outstanding obligations before escalation.')
    return {}
def analyze(x,c):
    record=contract.record(x)
    note=contract.missing(record)
    if note:
        return contract.display(record,contract.pending(record,note),'Evidence gate')
    if c['provider']=='local':return local(x)
    raw=call(c,contract.request_text(record),system=PROMPT)
    return contract.display(record,contract.check(record,raw),c['model'])

# Historical v0 examples only.
def validate_draft(x,o,c):
    source=x['title']+' '+x.get('day','')+' '+x['body']
    names='line level summary scope reason action owner event deadline quote kind applicable requirement relevance urgency timing research'.split()
    if not isinstance(o,dict) or o.get('scope') not in ('Direct','Indirect','Unclear','None'):raise ValueError('Invalid scope')
    if not all(isinstance(o.get(n),str) and 0<len(o[n].strip())<900 for n in names):raise ValueError('Invalid fields')
    if o['line'] not in lines or o['level'] not in levels:raise ValueError('Use an allowed business line and impact level exactly')
    if o['quote'] not in (x['body'] or x['title']) or len(o['quote'])<min(18,len(x['body'] or x['title'])):
        raise ValueError('Copy 8 to 12 consecutive words EXACTLY from the body, including original punctuation, spaces, footnotes and case. Do not repair PDF text.')
    if not x['body'] and (o['scope']!='Unclear' or o['quote']!=x['title'] or 'title only' not in o['summary'].lower().replace('-',' ')):
        raise ValueError('Title only requires explicit uncertainty and exact full title')
    if o['event']!='Unverified' and o['event'] not in x['body']:raise ValueError('Unsupported event date')
    if o['deadline']!='Unverified' and o['deadline'] not in x['body']:raise ValueError('Unsupported date')
    if set(re.findall(r'\d+',o['summary']+' '+o['action']))-set(re.findall(r'\d+',source)):raise ValueError('Unsupported number')
    if o['kind'] not in KINDS or o['relevance'] not in ('Relevant','Irrelevant','Unclear') or any(o[k] not in levels+['Unclear'] for k in ('urgency','research')):
        raise ValueError('Use exact kind, relevance, urgency and research labels')
    impacts,teams=o.get('impacts'),o.get('teams')
    if not isinstance(impacts,list) or not impacts or any(v not in IMPACTS for v in impacts):
        raise ValueError('impacts must be a JSON array using only these exact values: '+', '.join(IMPACTS))
    if len(impacts)>1 and set(impacts)&{'Unclear','No Material Impact'}:
        raise ValueError('No Material Impact and Unclear must stand alone')
    if not isinstance(teams,dict) or set(teams)!=set(TEAMS) or not all(isinstance(v,str) and 0<len(v.strip())<500 for v in teams.values()):
        raise ValueError('Provide four team strings using the exact names')
    draft=dict({n:o[n] for n in names},impacts=list(dict.fromkeys(impacts)),teams={k:v.strip() for k,v in teams.items()},
               prompt_id=PROMPT_ID,topic='Model draft',engine=c['model'],basis='Body' if x['body'] else 'Title')
    if not x['body']:
        draft.update(dict.fromkeys(['applicable','requirement','urgency','research','relevance'],'Unclear'))
        draft.update(impacts=['Unclear'],teams={t:('Verify the original notice before assessing scope.' if t=='Compliance' else 'None') for t in TEAMS})
    elif draft['relevance']=='Irrelevant' and (draft['impacts']!=['No Material Impact'] or draft['level']!='Low' or draft['research'] in ['High','Medium']):
        raise ValueError('Reconcile relevance with impact and research value')
    draft['routes']=routes(draft)
    return draft
