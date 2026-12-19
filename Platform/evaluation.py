"""Reproduce historical routing against frozen desk labels. No live DB edits."""
from analysis_engine import BASE,local
import json,csv
from collections import Counter
def score(level,ref):
    pred=level!='Low'
    return ('T' if pred==(ref=='review') else 'F')+('P' if pred else 'N')
def replay():
    labels=json.loads((BASE/'reference.json').read_text('utf8'))
    rows=[]
    def add(d,r,t,u,ref,reason,group,old=None):
        level=local(dict(title=t,reg=r,url=u,body=''))['level']
        rows.append(dict(group=group,day=d,reg=r,title=t,url=u,reference=ref.title(),reason=reason,
            baseline=old or '',before=score(old,ref) if old else '',level=level,result=score(level,ref)))
    for d,r,t,u,*_ in json.loads((BASE/'snapshot.json').read_text('utf8')):
        old,ref,why=labels[u]
        add(d,r,t,u,ref,why,'Window',old)
    extra={'26EC31':'Check underlying exposure through trustees','26EC29':'Check onboarding controls and licence scope','26EC13':'Review country screening'}
    for d,t,u in json.loads((BASE/'older.json').read_text('utf8')):
        why=extra.get(u[-6:])
        add(d,'SFC',' '.join(t.split()),u,'review' if why else 'archive',why or 'No specific employer action visible in headline','Earlier')
    (BASE/'static/replay.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    with (BASE/'static/replay.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return rows
if __name__=='__main__':
    rows=replay()
    for group in ('Window','Earlier'):
        print(group,*[Counter(x[field] for x in rows if x['group']==group) for field in ('before','result')])
        for x in rows:
            if x['group']==group and x['result'].startswith('F'):print(x['result'],x['title'][:90])
