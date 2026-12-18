from playwright.sync_api import sync_playwright
import requests,bs4,json,pathlib,concurrent.futures
ia='https://www.ia.org.hk/en/infocenter/press_releases/index.html'
def test(url):
 r=requests.get(url,timeout=12)
 print(url,r.status_code,r.headers.get('cf-mitigated'),len(r.content),bs4.BeautifulSoup(r.content,'html.parser').get_text(' ',strip=True)[:130],flush=True)
 if r.ok:pathlib.Path('SourceCheck',url.split('/')[-1]).write_bytes(r.content)
with concurrent.futures.ThreadPoolExecutor(2) as ex:
 list(ex.map(test,[ia,'https://www.ia.org.hk/robots.txt','https://www.ia.org.hk/sitemap.xml','https://www.ia.org.hk/en/legislative_framework/circulars/reg_matters/circulars_on_regulatory_matters_2026.html']))
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome')
 for i,u in enumerate([json.loads(pathlib.Path('V2/snapshot.json').read_text('utf8'))[0][3],ia]):
  t=b.new_page()
  t.on('response',lambda r:print(r.status,r.url[:160],flush=True) if 'sfc.hk' in r.url and r.request.resource_type in ('xhr','fetch','document') else None)
  r=t.goto(u,wait_until='domcontentloaded',timeout=20000)
  t.wait_for_timeout(4000)
  print(r.status,t.title(),t.locator('body').inner_text()[:360],flush=True)
  pathlib.Path('SourceCheck',str(i)+'.html').write_text(t.content(),'utf8')
 b.close()
