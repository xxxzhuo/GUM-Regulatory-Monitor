from app import db,now,init,date,timedelta,json,regs
import sys
sys.stdout.reconfigure(encoding='utf8')
init()
start=str(date.fromisoformat(now()[:10])-timedelta(days=7))
with db() as c:
    for r in regs:
        record=c.execute('select * from runs where reg=? order by rowid desc limit 1',(r,)).fetchone()
        if record:print(dict(record))
    for a in c.execute('select payload from notices'):
        x=json.loads(a[0])
        if x['status']=='Dismissed' or x['day']<start:continue
        print(json.dumps({k:x[k] for k in ('day','reg','url','title','summary','action','basis','status','level','source','owner')},ensure_ascii=False))
