from selenium import webdriver
from selenium.webdriver.common.by import By
from pathlib import Path
import time,sys,traceback
base=Path(__file__).resolve().parent
opt=webdriver.ChromeOptions()
opt.add_argument('--window-size=1350,960')
with webdriver.Chrome(options=opt) as b:
 b.set_page_load_timeout(45)
 b.get('https://www.ia.org.hk/en/')
 last=''
 for n in range(900):
  try:
   title=b.title
   if title!=last or n in [5,20]:
    print(n,title,b.find_element(By.TAG_NAME,'body').text[:240],flush=True)
    last=title
   if 'Insurance Authority' in title and not (base/'home_ia.html').exists():
    time.sleep(2)
    (base/'home_ia.html').write_text(b.page_source,'utf8')
    print(b.find_element(By.TAG_NAME,'body').text[:1800],flush=True)
   task=base/'ia_action.txt'
   if task.exists():
    code=task.read_text('utf8')
    task.unlink()
    if code.strip()=='stop':break
    if code.strip()=='save':(base/'whats_ia.html').write_text(b.page_source,'utf8')
  except Exception:traceback.print_exc()
  time.sleep(1)
