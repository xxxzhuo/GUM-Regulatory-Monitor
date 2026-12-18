"""Read the IA What's New page with Selenium, or import a browser-saved copy."""
import csv,sys,re,time,hashlib
from pathlib import Path
from urllib.parse import urljoin,urlsplit,unquote
from datetime import datetime
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException
root=Path(__file__).resolve().parent
home='https://www.ia.org.hk/en/'
def clean(t):return ' '.join(t.split())
def official(u):
 return urlsplit(u).scheme=='https' and urlsplit(u).hostname=='www.ia.org.hk'
def challenge(html):
 soup=BeautifulSoup(html,'html.parser')
 title=soup.title.get_text(strip=True).lower() if soup.title else ''
 if 'attention required' in title or 'sorry, you have been blocked' in soup.get_text(' ',strip=True).lower():return 'BLOCKED'
 if any(t in title for t in ['just a moment','请稍候','請稍候']) or soup.select_one('#challenge-running,#challenge-form,#challenge-stage'):return 'VERIFICATION'
 return ''
def wait(b):
 shown=False
 def done(d):
  nonlocal shown
  state=challenge(d.page_source)
  if state=='BLOCKED':raise ValueError('Blocked by site. Stopping.')
  if state:
   if not shown:print('Complete the verification in Chrome if offered. Waiting up to 120 seconds.',flush=True)
   shown=True
   return False
  return ('Insurance Authority' in d.title or '保險業監管局' in d.title or '保险业监管局' in d.title) and d.find_elements(By.CSS_SELECTOR,'a[href]') and d.execute_script('return document.readyState')=='complete'
 WebDriverWait(b,120,poll_frequency=1).until(done)
 time.sleep(1)
def find_page(html):
 soup=BeautifulSoup(html,'html.parser')
 for a in soup.select('a[href]'):
  if re.fullmatch(r"what['’]?s new|最新消息|最新動態",clean(a.get_text(' ',strip=True)),re.I):
   u=urljoin(home,a['href'])
   if official(u):return u
def getdate(s):
 for pat,fmt in [(r'\d{1,2} [A-Za-z]+ 20\d\d','%d %B %Y'),(r'\d{1,2} [A-Za-z]+ 20\d\d','%d %b %Y'),(r'\d{1,2}[./-]\d{1,2}[./-]20\d\d','%d/%m/%Y'),(r'20\d\d[-/]\d{1,2}[-/]\d{1,2}','%Y/%m/%d')]:
  m=re.search(pat,s)
  if m:
   try:return datetime.strptime(re.sub('[.-]','/',m[0]),fmt).date().isoformat()
   except ValueError:pass
 return ''
def parse(html,url):
 if challenge(html):raise ValueError('Verification page detected. Please provide the actual announcements page.')
 soup=BeautifulSoup(html,'html.parser')
 for node in soup.select('nav,header,footer,script,style,[role=navigation],.breadcrumb'):node.decompose()
 section=soup.select_one('main, [role=main], #mainContent, #content') or soup
 rows={}
 for a in section.select('a[href]'):
  u=urljoin(url,a['href'])
  if not official(u) or u.split('#')[0]==url.split('#')[0]:continue
  title=clean(a.get_text(' ',strip=True) or a.get('title',''))
  date=''
  for node in list(a.parents)[:5]:
   s=clean(node.get_text(' ',strip=True))
   if len(s)>750 or len(node.select('a[href]'))>5:break
   date=getdate(s)
   if date:break
  if not date or len(title)<9:continue
  if u not in rows or len(title)>len(rows[u][1]):rows[u]=(date,title,u)
 return rows
def save(rows):
 if not rows:raise ValueError('No dated links detected. Do not interpret as an empty feed.')
 f=root/'IA-WhatsNew.csv'
 tmp=f.with_suffix('.tmp')
 with tmp.open('w',encoding='utf-8-sig',newline='') as fp:
  w=csv.writer(fp)
  w.writerow(['date','title','url'])
  w.writerows(sorted(rows.values(),reverse=True))
 tmp.replace(f)
 print(len(rows),f,flush=True)
def run():
 if len(sys.argv)>1:
  files=[Path(p) for p in sys.argv[1:]]
  rows={}
  for f in files:rows.update(parse(f.read_text('utf8'),home+'whatsnew/index.html'))
  save(rows)
  return
 with webdriver.Chrome() as b:
  b.get(home)
  wait(b)
  u=find_page(b.page_source)
  if not u:raise ValueError("No official What's New navigation link")
  print(u,flush=True)
  b.get(u)
  wait(b)
  rows={}
  for n in range(10):
   if not official(b.current_url):break
   html=b.page_source
   (root/f'whatsnew-{n}.html').write_text(html,'utf8')
   batch=parse(html,b.current_url)
   if not batch or not (batch.keys()-rows.keys()):raise ValueError('Unexpected page or duplicate pagination. Previous CSV preserved.')
   rows.update(batch)
   links=[a for a in b.find_elements(By.CSS_SELECTOR,'a[href]') if a.is_displayed() and (clean(a.text).lower() in ('next','next page','下一頁') or a.get_attribute('rel')=='next')]
   if not links or not official(links[0].get_attribute('href')):break
   links[0].click()
   wait(b)
  save(rows)
if __name__=='__main__':
 try:run()
 except (TimeoutException,ValueError) as e:
  msg='Timed out waiting for IA' if isinstance(e,TimeoutException) else str(e)
  sys.exit(msg+' No new results recorded. Existing CSV preserved.')

