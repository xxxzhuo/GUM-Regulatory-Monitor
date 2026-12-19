import os, requests, csv, json, html, re, sys, calendar
from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote,urlsplit
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
BASE=Path(__file__).resolve().parent
def public_pages(reg, year):
    for page in range(50):
        if reg=='MPFA':
            response=requests.post('https://www.mpfa.org.hk/api/feature/pressrelease/data',
                json=dict(year='null',currentPage=page,pageSize=100,currentLanguage='en',dataSourceId='{FDB292CA-7C79-43B7-A40B-D546423BBF74}'),timeout=20)
            response.raise_for_status()
            yield [(datetime.strptime(x['date'],'%d/%m/%Y').date().isoformat(),
                    html.unescape(re.sub('<.*?>','',x['title'])),'https://www.mpfa.org.hk'+x['url'],'')
                   for x in response.json()['news']]
        elif reg=='SFC':
            response=requests.post('https://apps.sfc.hk/edistributionWeb/api/circular/search',
                json=dict(lang='EN',category='all',year=year,pageNo=page,pageSize=100,sort=dict(field='issueDate',order='desc')),timeout=20)
            response.raise_for_status()
            yield [(x['releasedDate'][:10],x['title'],'https://apps.sfc.hk/edistributionWeb/gateway/EN/circular/'+x['publicUrl'],'')
                   for x in response.json()['items']]
        elif reg=='AMCM':
            response=requests.get('https://www.amcm.gov.mo/api/v1.0/cms/news?PageSize=50&Page='+str(page+1),headers={'Api-Language':'en'},timeout=20)
            response.raise_for_status()
            yield [(x['date'][:10],x['title'],'https://www.amcm.gov.mo/en/news-notice/statement/detail/'+quote(x['slug'],safe='')+'/'+str(x['id']),x.get('content') or '')
                   for x in response.json()['data']['data']]
        else:
            raise ValueError('Use separate IA index')
    raise ValueError('Page limit reached')

def collect(reg,START,END,articles=None):
    seen=set()
    years=range(START.year,END.year+1) if reg=='SFC' else [None]
    for year in years:
        for batch in public_pages(reg,year):
            if not batch:break
            fresh=False
            for day,title,url,content in batch:
                date.fromisoformat(day)
                if url in seen:continue
                seen.add(url)
                fresh=True
                if articles is not None and reg=='AMCM':
                    from bs4 import BeautifulSoup
                    articles[url.rsplit('/',1)[1]]=BeautifulSoup(content,'html.parser').get_text(' ',strip=True)
                yield day,title,url
            if min(x[0] for x in batch)<=str(START) or not fresh:break
            if year and year>START.year and len(batch)<100:break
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
 if r=='IA' and re.search('mental health|premium financing|intermediary for nine months',t,re.I):
  return 'Insurance & benefits','Medium','IA listed “'+t+'”.','Verify benefits or intermediary exposure before changing guidance.'
 if r=='SFC' and re.search('private market assets|cyber mapping',t,re.I):
  return 'MPF · scope check','Medium','SFC published “'+t+'”.','Ask trustees about asset exposure or confirm participation with IT and Compliance.'
 return before_sfc(r,t,u)
def before_sfc(r,t,u):
 if r=='MPFA' and re.search(r'stepping up verification|approval mechanism|register with eMPF|suspends ',t,re.I):
  return 'MPF','Medium','MPFA published “'+t+'”.','Check the member journey, eligible investments or conduct controls with the relevant lead.'

 line={'AMCM':'Macau','IA':'Insurance & benefits','MPFA':'MPF','SFC':'MPF · scope check'}[r]
 if re.search('occupational retirement|ORSO',t,re.I): line='ORSO'
 for pattern,level,s,a in rules:
  if re.search(pattern,t,re.I):
   if pattern.startswith('phase one') and not u.endswith('/20261125'): continue
   return line,level,s,a
 if r=='AMCM' and re.search('statistics|reserves|interest rates|portfolio investment survey',t,re.I):
  topic,period=re.split(r' [–-] ',t,maxsplit=1) if re.search(' [–-] ',t) else (t,'')
  return line,'Low','AMCM published '+(topic if topic.startswith("Macao") else topic[:1].lower()+topic[1:])+(' for '+period if period else '')+'.','Market data only. Retain for research unless the release changes a pension or insurance process.'
 if re.search(r'new requirements?|must |deadline|amendments? to|pension reform|intermediar(y|ies) conduct',t,re.I):
  return line,'Medium',r+' published “'+t+'”.','Scope uncertain. Verify addressees, effective date and any required action with Compliance.'
 return line,'Low',r+' published “'+t+'”.','No direct change apparent in the title. Keep for sampling and check attachments before closing.'
