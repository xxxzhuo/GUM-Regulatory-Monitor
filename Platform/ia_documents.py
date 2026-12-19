"""Import official IA documents. No cookie is stored."""
import json,re,time,requests,sys
from pathlib import Path
from getpass import getpass
from urllib.parse import urlsplit
from articles import PdfReader,BytesIO,BeautifulSoup
root=Path(__file__).resolve().parent
def parse(raw,title):
    if raw.startswith(b'%PDF'):
        doc=PdfReader(BytesIO(raw))
        text=' '.join(p.extract_text() or '' for p in doc.pages)
    else:
        soup=BeautifulSoup(raw,'html.parser')
        if soup.select_one('#challenge-form,#challenge-running') or re.search('just a moment|attention required|access denied',soup.title.get_text() if soup.title else '',re.I):raise ValueError('Verification')
        for n in soup.select('header,nav,footer,script,style,aside,form,.breadcrumb'):n.decompose()
        node=soup.select_one('article,main,.content-area,#content,.page-content') or soup
        text=node.get_text(' ',strip=True)
        words=set(re.findall('[a-z]{5,}',title.lower()))-{'authority','insurance'}
        if words and not words.intersection(soup.get_text(' ',strip=True).lower().split()):raise ValueError('Verify title')
    text=' '.join(text.split())
    if len(text)<180:raise ValueError('No readable body')
    return text
def run(cookie=''):
    import app
    app.init()
    with app.db() as c:
        items=[json.loads(r[0]) for r in c.execute('select payload from notices')]
    urls=[x for x in items if x['reg']=='IA' and not x['body']]
    n=0
    with requests.Session() as session:
        for x in urls:
            u=x['url']
            if not u.startswith('https://www.ia.org.hk/') or urlsplit(u).netloc!='www.ia.org.hk':continue
            try:
                h={'Referer':'https://www.ia.org.hk/en/whatsnew/what_s_new.html'}
                if cookie:h['Cookie']=cookie
                r=session.get(u,headers=h,timeout=18,allow_redirects=False)
                if r.status_code in (403,429) or r.headers.get('cf-mitigated'):
                    print('Access limited. Stopped without saving a challenge page.')
                    break
                r.raise_for_status()
                body=parse(r.content,x['title'])
                app.upsert([x['day'],'IA',x['title'],u],body,x['source'])
                n+=1
                print(n,u.split('/')[-1],len(body),flush=True)
            except Exception as e:print('Review',u.split('/')[-1],type(e).__name__)
            time.sleep(1)
    app.analyze_missing()
    app.health('IA documents',f'{n} added of {len(urls)} requested',n)
    print('Imported',n,'Still missing',len(urls)-n)
if __name__=='__main__':
    v=getpass('IA Cookie value (hidden, optional, never saved): ').strip() if '--session' in sys.argv else ''
    if v.lower().startswith('cookie:'):v=v[7:].strip()
    if any(c in v for c in '\r\n'):raise SystemExit('One line only')
    run(v)
