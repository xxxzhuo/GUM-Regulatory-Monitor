from selenium import webdriver
from selenium.webdriver.common.by import By
from pathlib import Path
import time,sys
base=Path(__file__).resolve().parent
opt=webdriver.ChromeOptions()
opt.add_argument('--headless=new')
opt.add_argument('--window-size=1520,1200')
with webdriver.Chrome(options=opt) as b:
 b.set_page_load_timeout(35)
 b.get('https://www.ia.org.hk/en/')
 for n in range(20):
  print(b.title,flush=True)
  if 'Insurance Authority' in b.title or 'Attention Required' in b.title:break
  time.sleep(1)
 print(b.current_url,b.find_element(By.TAG_NAME,'body').text[:1600])
 if 'Insurance Authority' in b.title:
  (base/'home.html').write_text(b.page_source,'utf8')
  print([(a.text,a.get_attribute('href')) for a in b.find_elements(By.TAG_NAME,'a') if 'new' in a.text.lower() or 'more' in a.text.lower()][:16])

