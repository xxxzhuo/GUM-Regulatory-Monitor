"""One-time public IA history plus a read-only subscription cache."""
import json,html,sys,subprocess,re
from datetime import datetime,date
from pathlib import Path
from urllib.parse import urljoin,urlsplit
BASE=Path(__file__).resolve().parent
MAIL=BASE.parent/'Private'/'Mail'
HISTORY=BASE/'ia-history.json'
def validate(row):
    d,t,u=row
    date.fromisoformat(d)
    p=urlsplit(u)
    if p.scheme!='https' or p.netloc!='www.ia.org.hk' or p.query or any(c in u for c in '"<>\\'):
        raise ValueError('Not a public IA URL')
    t=' '.join(html.unescape(t).split())
    if not t or t[0] in '+-=@':raise ValueError('Invalid title')
    return [d,t,u.split('#')[0]]
def load(path):
    if not path.exists():return {}
    data=json.loads(path.read_text('utf-8-sig'))
    return {x[2]:x for x in map(validate,data.values())}
def ingest(file):
    obj=json.loads(Path(file).read_text('utf-8-sig'))
    rows=obj['press'] if isinstance(obj,dict) else obj
    if not isinstance(rows,list) or not rows:raise ValueError('Expected a nonempty press list')
    items=load(HISTORY)
    fresh={}
    skipped=0
    for a in rows:
        u=urljoin('https://www.ia.org.hk/en/whatsnew/press_releases.php',a['url'])
        if urlsplit(u).netloc!='www.ia.org.hk':
            skipped+=1
            continue
        d=datetime.strptime(a['date'],'%d/%m/%Y').date().isoformat()
        x=validate([d,a['name'],u])
        if x[2] not in fresh or fresh[x[2]][0]<d:fresh[x[2]]=x
    if not fresh:raise ValueError('No IA records')
    items.update(fresh)
    tmp=HISTORY.with_suffix('.tmp')
    tmp.write_text(json.dumps(items,ensure_ascii=False,indent=1),'utf8')
    tmp.replace(HISTORY)
    dates=[x[0] for x in fresh.values()]
    print('Response',len(rows),'unique IA',len(fresh),'external',skipped,'range',min(dates),max(dates))
def fetch(offline=False):
    hist=load(HISTORY)
    status='archive only'
    if not offline and (MAIL/'ia_mail.py').exists():
        try:
            res=subprocess.run([sys.executable,str(MAIL/'ia_mail.py')],capture_output=True,timeout=55)
            msg=res.stdout.decode('ascii','ignore').strip()
            status=msg if re.fullmatch(r'IA mail [0-9]+ / links [0-9]+ / review [0-9]+',msg) and not res.returncode else 'FAILED mail'
        except (OSError,subprocess.TimeoutExpired):status='FAILED mail'
    inbox={} if offline else load(MAIL/'ia-notices.json')
    data={**inbox,**hist}
    return list(data.values()),status+' · partial history',set(inbox)-set(hist)
if __name__=='__main__':ingest(sys.argv[1])
