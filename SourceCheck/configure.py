from pathlib import Path
p=Path(__file__).with_name('ia_whats_new.py')
s=p.read_text('utf8')
s=s.replace('def wait(b):', '''def challenge(html):
 soup=BeautifulSoup(html,'html.parser')
 title=soup.title.get_text(strip=True).lower() if soup.title else ''
 if 'attention required' in title or 'sorry, you have been blocked' in soup.get_text(' ',strip=True).lower():return 'BLOCKED'
 if any(t in title for t in ['just a moment','请稍候','請稍候']) or soup.select_one('#challenge-running,#challenge-form,#challenge-stage'):return 'VERIFICATION'
 return ''
def wait(b):
 shown=False''').replace(' def done(d):',''' def done(d):
  nonlocal shown
  state=challenge(d.page_source)
  if state=='BLOCKED':raise ValueError('Blocked by site. Stopping.')
  if state:
   if not shown:print('Complete the verification in Chrome if offered. Waiting up to 120 seconds.',flush=True)
   shown=True
   return False''').replace('WebDriverWait(b,180)','WebDriverWait(b,120,poll_frequency=1)')
s=s.replace('def parse(html,url):','''def parse(html,url):
 if challenge(html):raise ValueError('Verification page detected. Please provide the actual announcements page.')''')
s=s.replace(" with f.open('w',"," tmp=f.with_suffix('.tmp')\n with tmp.open('w',").replace(' print(len(rows),f',' tmp.replace(f)\n print(len(rows),f')
s=s.replace('   save(rows)\n','').replace('   if not batch or not (batch.keys()-rows.keys()):break',"""   if not batch or not (batch.keys()-rows.keys()):raise ValueError('Unexpected page or duplicate pagination. Previous CSV preserved.')""")
s=s.replace(" except TimeoutException:sys.exit('IA page not accessible. No new results recorded.')",""" except (TimeoutException,ValueError) as e:
  msg='Timed out waiting for IA' if isinstance(e,TimeoutException) else str(e)
  sys.exit(msg+' No new results recorded. Existing CSV preserved.')""")
p.write_text(s,'utf8')

