import requests, csv, json, html, re, sys, calendar
from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote,urlsplit
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
END=date.fromisoformat(sys.argv[1]) if len(sys.argv)>1 else datetime.now(timezone(timedelta(hours=8))).date()
y,m=divmod(END.year*12+END.month-4,12)
START=date(y,m+1,min(END.day,calendar.monthrange(y,m+1)[1]))
def collect(reg):
 if reg=='IA':
  for x in csv.DictReader(open('IA.csv',encoding='utf-8-sig')):
   if not x['url'].startswith('https://www.ia.org.hk/'): raise ValueError('IA domain')
   yield x['date'],x['title'],x['url']
 elif reg=='MPFA':
  j=requests.post('https://www.mpfa.org.hk/api/feature/pressrelease/data',json=dict(year='null',currentPage=0,pageSize=100,currentLanguage='en',dataSourceId='{FDB292CA-7C79-43B7-A40B-D546423BBF74}'),timeout=20).json()
  for x in j['news']:
   yield datetime.strptime(x['date'],'%d/%m/%Y').date().isoformat(),html.unescape(re.sub('<.*?>','',x['title'])),'https://www.mpfa.org.hk'+x['url']
 elif reg=='SFC':
  for yr in range(START.year,END.year+1):
   j=requests.post('https://apps.sfc.hk/edistributionWeb/api/circular/search',json=dict(lang='EN',category='all',year=yr,pageNo=0,pageSize=100,sort=dict(field='issueDate',order='desc')),timeout=20).json()
   for x in j['items']:
    yield x['releasedDate'][:10],x['title'],'https://apps.sfc.hk/edistributionWeb/gateway/EN/circular/'+x['publicUrl']
 else:
  j=requests.get('https://www.amcm.gov.mo/api/v1.0/cms/news?PageSize=50&Page=1',headers={'Api-Language':'en'},timeout=20).json()
  for x in j['data']['data']:
   yield x['date'][:10],x['title'],'https://www.amcm.gov.mo/en/news-notice/statement/detail/'+quote(x['slug'],safe='')+'/'+str(x['id'])
rules=[
('phase one.*portability.*commence','High','Phase One starts on 21 Dec 2026 for employees entering work or starting a new job from 1 May 2025.','Transfer rights change. Check eligibility before revising HR scripts and member FAQs.'),
('statutory audit','High','MPFA reminds employers and scheme administrators of their audit duties.','Existing duties are at stake. Ask administrators to verify auditor appointment records.'),
('unregistered','High','A court ruling highlights registration risks in MPF marketing.','Check presenter registration and advice boundaries before the next seminar.'),
('data breaches','Medium','The regulator flags risks around compromised client information.','Compliance should check incident procedures and confirm which entities are covered.'),
('anti-money|fatf','Medium','Financial crime controls are in focus.','Compare onboarding checks with the notice. Confirm licence scope first.'),
('premium levy','Medium','IA seeks views on fees and the levy on premiums.','Track potential renewal costs. Keep quotes unchanged pending a final decision.'),
('liquidity risk','Medium','The SFC addresses how fund managers manage liquidity.','Ask trustees whether any reviewed funds are in scope before changing benchmarks.'),
('early withdrawal','Medium','Checks on false early withdrawals have been strengthened.','Review member guidance on supporting evidence with trustees.'),
('account information','Low','A single enquiry service covers MPF account information.','Service news may inform member education. No rule change identified.'),
('portability','Medium','MPFA discusses members’ ability to transfer MPF savings.','Check for overlap with formal notices before updating training.'),
('consultation|guideline|pension scheme|insurance premium|effective date|mandatory contributions','Medium','A possible policy change needs verification.','Check addressees and dates before changing advice.')]
def classify(r,t,u):
 line={'AMCM':'Macau','IA':'Insurance & benefits','MPFA':'MPF','SFC':'MPF · scope check'}[r]
 if re.search('occupational retirement|ORSO',t,re.I): line='ORSO'
 for pattern,level,s,a in rules:
  if re.search(pattern,t,re.I):
   if pattern.startswith('phase one') and not u.endswith('/20261125'): continue
   return line,level,s,a
 topic=re.split(r' – | - |Circular to intermediaries ',t)[-1]
 return line,'Low',r+' reports on '+topic[:1].lower()+topic[1:]+'.','No direct change to employer or advisory work found in the headline. Retain for audit.'
def read(r):
 try:
  items=list(collect(r))
  if not items:raise ValueError('empty')
  out={}
  for d,t,u in items:
   if START<=date.fromisoformat(d)<=END:
    t=' '.join(t.split())
    if not t or urlsplit(u).scheme!='https':raise ValueError('bad row')
    out[u]=[d,r,t,u,*classify(r,t,u)]
  flag='manual sample' if r=='IA' else 'check depth' if min(x[0] for x in items)>str(START) else 'fetched'
  return list(out.values()),flag
 except Exception as e:return [],'FAILED '+type(e).__name__
regs=['MPFA','SFC','AMCM','IA']
if '--offline' in sys.argv:
 rows=json.loads(Path('snapshot.json').read_text(encoding='utf8'))
 rows=[[*x[:4],*classify(x[1],x[2],x[3])] for x in rows if str(START)<=x[0]<=str(END)]
 status={r:'snapshot' if r!='IA' else 'manual sample' for r in regs}
else:
 runs=list(ThreadPoolExecutor(4).map(read,regs))
 rows=sum([a for a,b in runs],[])
 status=dict(zip(regs,[b for a,b in runs]))
rows.sort(reverse=True)
print(START,END,status,len(rows))
if '--freeze' in sys.argv and not any('FAILED' in v for v in status.values()):
 Path('snapshot.json').write_text(json.dumps(rows,ensure_ascii=False,indent=1),encoding='utf8')
notes=json.loads(Path('notes.json').read_text(encoding='utf8'))
for x in rows:
 d,r,t,u,l,level,summary,action=x
 if u in notes and notes[u][0]==t: x[6]=notes[u][1]
 if 'webinar' in t.lower() and level=='Medium':
  x[5],x[7]='Low','Training resource. File for compliance learning unless the text adds a duty.'
 if 'article iv consultation' in t.lower():
  x[5],x[7]='Low','Economic outlook only. No pension or insurance proposal identified.'
 if 'account information enquiry' in t.lower():
  x[5],x[7]='Medium','Member support changes. Refresh the seminar walkthrough and helpdesk script.'
page=Path('template.html').read_text(encoding='utf8')
Path('Monitor.html').write_text(page.replace('DATA_HERE',json.dumps([rows,status,str(START),str(END)]).replace('<',r'\u003c')),encoding='utf8')
