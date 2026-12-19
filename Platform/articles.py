from sources import *
from bs4 import BeautifulSoup
from pypdf import PdfReader
from io import BytesIO
import logging
logging.getLogger('pypdf').setLevel(logging.ERROR)
def page(url):
    for attempt in range(2):
        try:
            r=requests.get(url,timeout=14,allow_redirects=False)
            if r.status_code!=200:raise ValueError('HTTP '+str(r.status_code))
            return r.content
        except requests.RequestException:
            if attempt:raise
def macao():
    news=requests.get('https://www.amcm.gov.mo/api/v1.0/cms/news?PageSize=50&Page=1',headers={'Api-Language':'en'},timeout=15).json()['data']['data']
    return {str(x['id']):BeautifulSoup(x['content'] or '', 'html.parser').get_text(' ',strip=True) for x in news}
def body(reg,url,am):
    if reg=='AMCM':raw=am.get(url.rsplit('/',1)[1],'')
    elif reg=='SFC':
        ref=url.split('refNo=')[-1]
        if not re.fullmatch(r'\d+EC\d+',ref):raise ValueError('ref')
        doc=page('https://apps.sfc.hk/edistributionWeb/api/circular/openFile?lang=EN&refNo='+ref)
        reader=PdfReader(BytesIO(doc))
        raw=' '.join(p.extract_text() or '' for p in reader.pages)
        raw=re.sub(r'54/F, One Island East.*?Page \d+ of \d+',' ',raw,flags=re.S)
    elif reg=='MPFA' and url.startswith('https://www.mpfa.org.hk/'):
        soup=BeautifulSoup(page(url),'html.parser')
        node=soup.select_one('main .text-editor') or soup.select_one('.text-editor')
        raw=node.get_text(' ',strip=True) if node else ''
    else:return ''
    raw=' '.join(raw.split())
    return raw if len(raw)>120 else ''
def fetch_all(rows,am=None):
    if am is None and any(x[1]=='AMCM' for x in rows):
        try:am=macao()
        except Exception:am={}
    def one(x):
        try:return x[3],body(x[1],x[3],am)
        except Exception:return x[3],''
    with ThreadPoolExecutor(3) as ex:return dict(ex.map(one,rows))
if __name__=='__main__':
    rows=json.loads((BASE/'snapshot.json').read_text('utf8'))
    data=fetch_all(rows)
    print(sum(bool(x) for x in data.values()))
    (BASE/'data/articles.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
