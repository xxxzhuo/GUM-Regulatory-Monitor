from flask import Flask,jsonify,request,send_from_directory,abort
from contextlib import contextmanager
import sqlite3,threading
from analysis_engine import *
from articles import fetch_all
import ia_source
import mail_push
app=Flask(__name__)
app.config['MAX_CONTENT_LENGTH']=20000000
DB=BASE/'data/monitor.db'
PORT=int(os.getenv('GUM_PORT','8765'))
regs=['MPFA','IA','SFC','AMCM']
lock=threading.Lock()
progress=''
examples=json.loads((BASE/'business_examples.json').read_text('utf8'))
v1_examples=json.loads((BASE/'brief_examples.json').read_text('utf8'))
def saved_profile(x):
    record=examples.get(x['url'])
    if not record or record['title']!=x['title'] or record['day']!=x['day']:return None
    if x['body'] and hashlib.sha256(x['body'].encode()).hexdigest()!=record['bodyhash']:return None
    result=dict(v1_examples.get(x['url'],record['output']))
    if x['body'] and result.get('brief'):result['basis']='Body'
    if not x['body'] and result['basis']=='Body':result['basis']='Saved excerpt'
    return result
def now():return datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='seconds')
@contextmanager
def db():
    conn=sqlite3.connect(DB,timeout=15)
    conn.row_factory=sqlite3.Row
    try:
        with conn:yield conn
    finally:conn.close()
def log(c,i,msg,old=''):
    c.execute('insert into events values (?,?,?,?)',(now(),i,msg,old))
def read(c,i):
    row=c.execute('select payload from notices where id=?',(i,)).fetchone()
    if not row:abort(404)
    return json.loads(row[0])
def save(c,x,msg):
    if not c.in_transaction:c.execute('BEGIN IMMEDIATE')
    old=c.execute('select payload from notices where id=?',(x['id'],)).fetchone()
    if old and not x['version']:raise ValueError('Already indexed')
    if old and json.loads(old[0])['version']!=x['version']:raise ValueError('Notice changed. Reload before saving.')
    x['version']+=1
    c.execute('insert or replace into notices values(?,?)',(x['id'],json.dumps(x,ensure_ascii=False)))
    log(c,x['id'],msg,old[0] if old else '')
def upsert(row,b,source):
    d,r,t,u=row[:4]
    if not u.startswith(('https://www.ia.org.hk/','https://www.mpfa.org.hk/','https://apps.sfc.hk/','https://www.amcm.gov.mo/')):raise ValueError('Unexpected origin')
    t=' '.join(t.split())
    i=hashlib.sha256(u.encode()).hexdigest()[:20]
    with db() as c:
        old=read(c,i) if c.execute('select 1 from notices where id=?',(i,)).fetchone() else {}
    if old and not b and old['title']==t:b=old['body']
    h=hashlib.sha256((d+t+b+source).encode()).hexdigest()
    if old.get('hash')==h:return 0
    x=dict(id=i,day=d,reg=r,title=t,url=u,body=b,hash=h,source=source,version=old.get('version',0),status='Pending',note='',updated=now())
    x.update(local(x))
    sample=saved_profile(x)
    if sample:x['suggestion']=sample
    with db() as c:save(c,x,'Changed · review reopened' if old else 'Indexed')
    return 1
def health(reg,status,n):
    with db() as c:
        c.execute('insert into runs values(?,?,?,?)',(now(),reg,status,n))
def ia(offline):
    rows,status,mail=ia_source.fetch(offline)
    for row in rows:upsert([row[0],'IA',*row[1:]],'','Email date' if row[2] in mail else 'IA index')
    health('IA',status,len(rows))
def init():
    DB.parent.mkdir(exist_ok=True)
    with db() as c:
        c.executescript("""create table if not exists notices(id text primary key,payload text);
        create table if not exists events(ts text,id text,msg text,old text);
        create table if not exists runs(ts text,reg text,status text,n integer);""")
        if c.execute("select count(*) from runs where reg='Seed'").fetchone()[0]:return
    data=json.loads((BASE/'data/articles.json').read_text('utf8'))
    rows=json.loads((BASE/'snapshot.json').read_text('utf8'))
    for x in rows:upsert(x,data.get(x[3],''),'Official listing')
    for r in ['MPFA','SFC','AMCM']:health(r,'Snapshot · 18 Dec 2026',sum(x[1]==r for x in rows))
    ia(True)
    health('Seed','Initialised',len(rows))
def sync():
    global progress
    end=date.fromisoformat(now()[:10])
    y,m=divmod(end.year*12+end.month-4,12)
    start=date(y,m+1,min(end.day,calendar.monthrange(y,m+1)[1]))
    for r in regs:
        progress='Checking '+r
        try:
            if r=='IA':
                ia(False)
                continue
            embedded={}
            records=list(collect(r,start,end,embedded))
            rows=[[d,r,t,u] for d,t,u in records if str(start)<=d<=str(end)]
            if not rows:raise ValueError('No rows')
            bodies=fetch_all(rows,embedded)
            changed=sum(upsert(x,bodies[x[3]],'Official listing') for x in rows)
            state='Checked' if min(x[0] for x in records)<=str(start) else 'Check depth'
            if not all(bodies.values()):state='Partial text'
            health(r,f'{state} · {changed} changed · {sum(bool(b) for b in bodies.values())} bodies',len(rows))
        except Exception as e:health(r,'FAILED · '+type(e).__name__,0)
    analyze_missing()

def analyze_missing():
    """Submit one public notice at a time, resuming after interruption."""
    global progress
    cfg=config()
    if cfg['provider']=='local':return
    with db() as c:
        rows=[json.loads(r[0]) for r in c.execute('select payload from notices order by id')]
    pending=[x for x in rows if x['status']=='Pending' and not contract.missing(contract.record(x)) and
             (x.get('suggestion',{}).get('sample') or x.get('suggestion',{}).get('prompt_id')!=PROMPT_ID or
              x.get('suggestion',{}).get('engine')!=cfg['model'])]
    accepted=0
    for n,x in enumerate(pending,1):
        progress=f'Analysing {n}/{len(pending)}'
        try:
            rerun(x['id'],cfg,x['version'])
            accepted+=1
        except Exception as e:
            detail=str(e)[:100] if isinstance(e,ValueError) else type(e).__name__
            with db() as c:log(c,x['id'],'Analysis rejected · '+detail)
            if __name__=='__main__':print(x['id'],detail,flush=True)
    if pending:health('Model',f'{accepted}/{len(pending)} accepted',accepted)
    progress=''
def job(fn):
    global progress
    if not lock.acquire(False):raise ValueError('Another job is in progress')
    progress='Starting'
    def worker():
        global progress
        try:fn()
        except Exception as e:health('Job','FAILED · '+type(e).__name__,0)
        finally:
            progress=''
            lock.release()
    threading.Thread(target=worker,daemon=True).start()
    return jsonify(ok=True)
@app.before_request
def protect():
    if request.host.split(':')[0] not in ('127.0.0.1','localhost'):abort(403)
    origin=os.getenv('GUM_PUBLIC_ORIGIN')
    if origin and request.path.startswith('/api/config/'):abort(403)
    if request.method=='POST' and (request.headers.get('X-GUM')!='1' or request.headers.get('Origin','http://'+request.host)!=(origin or 'http://'+request.host)):abort(403)
@app.after_request
def headers(r):
    r.headers['Cache-Control']='no-store'
    r.headers['X-Frame-Options']='DENY'
    r.headers['Content-Security-Policy']="default-src 'self'; style-src 'self' 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'"
    return r
@app.errorhandler(Exception)
def error(e):
    return jsonify(error=str(e)[:150] if isinstance(e,ValueError) else type(e).__name__),getattr(e,'code',None) or 400
@app.get('/')
def home():return send_from_directory(BASE/'static','index.html')
@app.get('/api/analysis-prompt')
def analysis_prompt():
    return jsonify(version=PROMPT_ID,system=contract.SYSTEM,user=contract.USER)
def prepare_for_review(x):
    r=contract.record(x)
    note=contract.missing(r)
    if note:
        x['suggestion']=contract.display(r,contract.pending(r,note),'Evidence gate')
    if x['status']=='Pending' and not x.get('reviewed_draft') and x.get('suggestion',{}).get('decision')=='pending_source':
        x.update(level=None,line=None,summary='',action='',owner='',event='',deadline='',quote='',basis='Pending source',engine='Evidence gate',topic='Manual review')
        x.pop('assessment',None)
    x['calendar']=calendar_check(x.get('suggestion'),date.fromisoformat(now()[:10]))
@app.get('/api/state')
def state():
    with db() as c:
        rows=[json.loads(a[0]) for a in c.execute('select payload from notices')]
        for x in rows:
            prepare_for_review(x)
            x['size']=len(x.pop('body'))
        successes=[dict(r) for r in c.execute("""select reg,max(ts) as ts from runs
            where status not like '%FAILED%' and (status like 'Checked%' or
            status like 'Check depth%' or status like 'IA mail %') group by reg""")]
        rows.sort(key=lambda x:x['day'],reverse=True)
        rows.sort(key=lambda x:levels.index(x['level']) if x['level'] in levels else len(levels))
        runs=[dict(a) for a in c.execute("select * from runs where reg!='Seed' order by rowid desc limit 100")]
        events=[dict(a) for a in c.execute("select ts,id,msg from events where msg!='Indexed' order by rowid desc limit 80")]
    cfg=config()
    return jsonify(rows=rows,runs=runs,successes=successes,digestFormats=True,businessReview=True,briefVersion=PROMPT_ID,briefReplay=True,events=events,progress=progress,config=cfg,hasKey=bool(key(cfg)))
@app.get('/api/notice/<i>')
def notice(i):
    with db() as c:
        x=read(c,i)
        prepare_for_review(x)
        return jsonify(item=x,events=[dict(a) for a in c.execute('select ts,msg from events where id=? order by rowid desc',(i,))])
@app.post('/api/review/<i>')
def review(i):
    j=request.json
    with db() as c:
        x=read(c,i)
        if j['version']!=x['version']:raise ValueError('Stale review. Reopen the notice.')
        if j['status'] not in ['Pending','Approved','Escalated','Dismissed'] or j['level'] not in levels or j['line'] not in lines:raise ValueError('Invalid decision')
        for k in ['level','line','status','owner','summary','action','note']:
            if not isinstance(j[k],str) or len(j[k])>2500 or (k!='note' and not j[k].strip()):raise ValueError('Check '+k)
            x[k]=j[k].strip()
        if x['status'] in ('Approved','Dismissed') and (not x['body'] or x['reg']=='SFC') and not x['note']:
            raise ValueError('Record your source or scope check in Reviewer note before closing.')
        if 'assessment' in j:
            a=j['assessment']
            if not isinstance(a,dict) or a.get('urgency') not in levels+['Unclear'] or a.get('relevance') not in ['Relevant','Irrelevant','Unclear']:
                raise ValueError('Check urgency and relevance')
            if not isinstance(a.get('impacts'),list) or not a['impacts'] or any(k not in IMPACTS for k in a['impacts']):
                raise ValueError('Select valid impact types')
            if len(a['impacts'])>1 and set(a['impacts'])&{'Unclear','No Material Impact'}:
                raise ValueError('Unclear and No Material Impact must each stand alone')
            if a['relevance']=='Irrelevant' and (x['level']!='Low' or a['impacts']!=['No Material Impact']):
                raise ValueError('Irrelevant requires Low and No Material Impact')
            x['assessment']={k:a[k] for k in ('urgency','relevance','impacts')}
        x['reviewed_draft']=True
        x['updated']=now()
        save(c,x,x['status']+' · '+x['level']+' · '+x['note'][:120])
    delivery=None
    if x['status']=='Approved':
        try:delivery=mail_push.deliver(db,now,only=i)
        except Exception:delivery='Unconfirmed'
    return jsonify(ok=True,delivery=delivery)

@app.route('/api/mail/preview',methods=['GET','POST'])
def mail_preview():
    filters=request.json if request.method=='POST' else request.args
    cfg=mail_push.destination(mail_push.settings(),filters)
    with db() as c:
        draft,_=mail_push.preview(c,cfg,filters=filters)
    return jsonify(draft)

@app.post('/api/mail/send')
def mail_send():
    if os.getenv('GUM_PUBLIC_ORIGIN') and not request.json.get('recipient'):abort(400)
    return jsonify(delivery=mail_push.deliver(db,now,token=request.json.get('token'),filters=request.json))
@app.post('/api/sync')
def refresh():return job(sync)
@app.post('/api/ia')
def upload():
    if lock.locked():raise ValueError('Wait for sync')
    tmp=BASE/'data/import.tmp'
    try:
        tmp.write_bytes(request.data)
        ia_source.ingest(tmp)
        ia(True)
    finally:tmp.unlink(missing_ok=True)
    return job(analyze_missing)
@app.post('/api/config/<action>')
def settings(action):
    c=validate_config(request.json)
    if action=='test':
        if c['provider']=='local':embed(['GUM pension review'])
        elif call(c,'Respond with exactly this JSON object: {"ok":true}').get('ok')!=True:raise ValueError('Invalid model response')
    elif action=='save':
        temp=BASE/'data/config.tmp'
        temp.write_text(json.dumps(c),'utf8')
        temp.replace(BASE/'data/config.json')
    else:abort(404)
    return jsonify(ok=True)
def rerun(i,cfg,version):
    with db() as c:x=read(c,i)
    if version!=x['version'] or x['status']!='Pending':raise ValueError('Reopen as Pending before analysis')
    result=analyze(x,cfg)
    if cfg['provider']=='local' and not result.get('brief'):
        x.update(result)
        x.pop('suggestion',None)
    else:
        x['suggestion']=result
    x['updated']=now()
    with db() as c:save(c,x,'Draft generated · '+result['engine'])
@app.post('/api/analyze')
def ai():
    ids=request.json['items']
    if not 1<=len(ids)<=100:raise ValueError('Choose 1–100 pending items')
    cfg=config()
    if len(ids)==1:
        rerun(ids[0]['id'],cfg,ids[0]['version'])
        return jsonify(ok=True)
    def batch():
        global progress
        n=0
        for k,x in enumerate(ids):
            progress=f'Analysing {k+1}/{len(ids)}'
            try:
                rerun(x['id'],cfg,x['version'])
                n+=1
            except Exception as e:
                with db() as c:log(c,x['id'],'Analysis rejected · '+type(e).__name__)
                if k>=2 and not n:break
        health('Model',f'{n}/{len(ids)} accepted',n)
    return job(batch)
@app.post('/api/document/<i>')
def document(i):
    from ia_documents import parse
    with db() as c:x=read(c,i)
    if x['reg']!='IA':abort(400)
    raw=request.data
    if x['url'].lower().endswith('.pdf')!=raw.startswith(b'%PDF'):raise ValueError('Check file type')
    body=parse(raw,x['title'])
    upsert([x['day'],'IA',x['title'],x['url']],body,x['source'])
    return job(analyze_missing)
if __name__=='__main__':
    from waitress import serve
    init()
    if '--analyze-missing' in sys.argv:analyze_missing()
    elif '--sync' in sys.argv:sync()
    else:serve(app,host='127.0.0.1',port=PORT,threads=6)
