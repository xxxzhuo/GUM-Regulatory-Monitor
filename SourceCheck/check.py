"""Run from any directory. Read V2 collectors without touching delivery files."""
import os,sys,csv,re,json,requests,hashlib,datetime,time,io,concurrent.futures
from pathlib import Path
from urllib.parse import urljoin,parse_qs,urlsplit
from bs4 import BeautifulSoup
from pypdf import PdfReader
here=Path(__file__).resolve().parent
os.chdir(here.parent/'V2')
d=sys.argv[1] if len(sys.argv)>1 else '2026-12-18'
sys.argv=['monitor.py',d]
ns={}
exec(Path('monitor.py').read_text('utf8').split('rules=[')[0],ns)
start,end=map(str,[ns['START'],ns['END']])
amcm={}
def get(u,**kw):
 r=requests.get(u,timeout=15,**kw)
 r.raise_for_status()
 return r
def norm(t):return ' '.join(t.split())
def text(t):return norm(BeautifulSoup(t or '','html.parser').get_text(' ',strip=True))
def work(reg):
 result=[]
 def add(kind,url,title='',body='',status='OK',date=''):
  result.append([reg,kind,date,title,url,status,len(body),hashlib.sha256(body.encode()).hexdigest() if body else ''])
 try:
  if reg=='IA':
   index='https://www.ia.org.hk/en/infocenter/press_releases/index.html'
   r=requests.get(index,timeout=15)
   if not r.ok:
    add('index',index,status=str(r.status_code)+' '+('Cloudflare' if 'cloudflare' in r.text.lower() else 'blocked'))
    return result
   links=BeautifulSoup(r.content,'html.parser').select('a[href]')
   items=[]
   for link in links:
    u=urljoin(index,link['href'])
    m=re.fullmatch(r'https://www.ia.org.hk/en/infocenter/press_releases/(\d{8})(?:_\d+)?\.html',u)
    if m:items.append((datetime.datetime.strptime(m[1],'%Y%m%d').date().isoformat(),link.get_text(' ',strip=True),u))
  elif reg=='AMCM':
   data=get('https://www.amcm.gov.mo/api/v1.0/cms/news?PageSize=50&Page=1',headers={'Api-Language':'en'}).json()['data']['data']
   items=[]
   for a in data:
    u='https://www.amcm.gov.mo/en/news-notice/statement/detail/'+requests.utils.quote(a['slug'],safe='')+'/'+str(a['id'])
    amcm[u]=a
    items.append((a['date'][:10],a['title'],u))
  else:items=list(ns['collect'](reg))
  match={u:(date,norm(t)) for date,t,u in items if start<=date<=end}
  if not match:add('index','',status='empty or unparsed')
  for u,(date,t) in match.items():
   try:
    files=[]
    if reg=='MPFA':
     el=BeautifulSoup(get(u).content,'html.parser').select_one('main .text-editor')
     body=norm(el.get_text(' ',strip=True))
     if body.startswith(t):body=body[len(t):].strip()
     files=[urljoin(u,a['href']) for a in el.select('a[href]') if '.pdf' in a['href'].lower()]
    elif reg=='AMCM':
     body=text(amcm[u]['content'])
     files=[a['file'] for a in amcm[u]['fileInfo'] or [] if a.get('file')]
    elif reg=='SFC':
     ref=parse_qs(urlsplit(u).query)['refNo'][0]
     data=get('https://apps.sfc.hk/edistributionWeb/api/circular/content',params=dict(refNo=ref,lang='EN')).json()
     if data['refNo']!=ref:raise ValueError('reference mismatch')
     body=text(data['html'])
     files=['https://apps.sfc.hk/edistributionWeb/api/circular/openAppendix?lang=EN&refNo='+ref+'&appendix='+str(i) for i,_ in enumerate(data['appendixDocList'] or [])]
    else:
     el=BeautifulSoup(get(u).content,'html.parser').select_one('main,article,#content')
     body=norm(el.get_text(' ',strip=True)) if el else ''
    add('notice',u,t,body,'OK' if len(body)>=100 else 'short or missing',date)
    for f in dict.fromkeys(files):
     try:
      if urlsplit(f).hostname not in ('cdn.amcm.gov.mo','apps.sfc.hk','www.mpfa.org.hk') or not f.startswith('https://'):continue
      b=get(f).content
      if not b.startswith(b'%PDF'):add('attachment',f,t,status='not PDF',date=date);continue
      pdf=PdfReader(io.BytesIO(b))
      first=norm(pdf.pages[0].extract_text() or '')
      add('attachment',f,t,first,'OK' if first else 'PDF no text',date)
     except Exception as e:add('attachment',f,t,status=str(e)[:90],date=date)
   except Exception as e:add('notice',u,t,status=str(e)[:90],date=date)
   time.sleep(.22)
 except Exception as e:add('index','',status=str(e)[:140])
 return result
with concurrent.futures.ThreadPoolExecutor(4) as ex:
 rows=sum(ex.map(work,['MPFA','SFC','AMCM','IA']),[])
with (here/('audit-'+end+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f)
 w.writerow(['source','kind','date','title','url','status','characters','sha256'])
 w.writerows(rows)
from collections import Counter
print(start,end,Counter((r[0],r[1],r[5]) for r in rows))
snapshot=json.loads(Path('snapshot.json').read_text('utf8'))
if end=='2026-12-18':
 print('V2 matched URLs',Counter(r[0] for r in rows if r[4] in {x[3] for x in snapshot} and r[5]=='OK'))

