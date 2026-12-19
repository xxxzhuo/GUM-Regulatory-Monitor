"""Internal digest delivery. Credentials never enter Flask responses."""
import ctypes as ct
import hashlib
import os
import re
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from pathlib import Path
from dotenv import dotenv_values

BASE = Path(__file__).resolve().parent
PRIVATE = BASE.parent / 'Private' / 'Mail'


def settings():
    env = dotenv_values(BASE / '.env')
    def get(name, default=''):
        return os.getenv('GUM_MAIL_' + name, env.get('GUM_MAIL_' + name) or default).strip()
    host, sender, password = get('HOST'), get('FROM'), get('PASSWORD')
    vault = None
    if not (host or sender or password) and os.name == 'nt':
        script = PRIVATE / 'Send.ps1'
        path = PRIVATE / 'smtp.dpapi'
        if script.is_file() and path.is_file():
            match = re.search(r"(?m)^\$address='([^'\s]+@qq\.com)'", script.read_text('utf-8-sig'))
            if match:
                host, sender, vault = 'smtp.qq.com', match[1], path
    mode = get('TLS', 'starttls').lower()
    port = get('PORT', '465' if mode == 'ssl' else '587')
    to = get('TO', sender)
    valid = all(re.fullmatch(r"[\w.+%-]+@[\w.-]+\.[a-zA-Z]{2,}", a, re.ASCII) for a in (sender, to))
    ready = bool(valid and host and (password or vault) and mode in ('ssl','starttls')
                 and port.isascii() and port.isdigit() and len(port)<=5 and 0<int(port)<65536)
    return dict(ready=ready,host=host,sender=sender,to=to,user=get('USER',sender),
                password=password,vault=vault,port=int(port) if ready else 0,mode=mode,
                auto=ready and get('AUTO_APPROVED')=='1')


def windows_code(path):
    class Blob(ct.Structure):
        _fields_ = [('size', ct.c_uint32), ('data', ct.c_void_p)]
    raw = path.read_bytes()
    src, dst = Blob(len(raw),ct.cast(ct.c_char_p(raw),ct.c_void_p)), Blob()
    if not ct.windll.crypt32.CryptUnprotectData(ct.byref(src),None,None,None,None,1,ct.byref(dst)):
        raise ValueError('Unable to read local mail credential')
    try:
        return ct.string_at(dst.data,dst.size).decode('utf-16-le')
    finally:
        ct.memset(dst.data,0,dst.size)
        ct.windll.kernel32.LocalFree(ct.c_void_p(dst.data))


def transmit(cfg, draft):
    msg = EmailMessage()
    msg['From'], msg['To'], msg['Subject'] = cfg['sender'], cfg['to'], draft['subject']
    msg['Date'], msg['Message-ID'] = formatdate(localtime=True), make_msgid()
    msg.set_content(draft['body'])
    context = ssl.create_default_context()
    if cfg['mode']=='ssl':
        client = smtplib.SMTP_SSL(cfg['host'],cfg['port'],timeout=20,context=context)
    else:
        client = smtplib.SMTP(cfg['host'],cfg['port'],timeout=20)
    try:
        if cfg['mode']=='starttls':
            client.starttls(context=context)
        client.login(cfg['user'],windows_code(cfg['vault']) if cfg['vault'] else cfg['password'])
        try:
            client.send_message(msg)
        except (smtplib.SMTPResponseException,smtplib.SMTPRecipientsRefused):
            raise
        except OSError:
            return 'Unconfirmed'
        return 'Accepted'
    finally:
        client.close()


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()

def destination(cfg, filters):
    address=(filters or {}).get('recipient')
    if not address:
        if os.getenv('GUM_PUBLIC_ORIGIN'):
            return dict(cfg,to='',ready=False)
        return cfg
    if not isinstance(address,str) or len(address)>254 or not re.fullmatch(r'[\w.+%-]+@[\w.-]+\.[a-zA-Z]{2,}',address,re.ASCII):
        raise ValueError('Enter a single valid email address.')
    return dict(cfg,to=address)


def digest_notice(x):
    if x['status']=='Approved':
        return x
    suggestion=x.get('suggestion') or {}
    b=suggestion.get('brief')
    if x['status']!='Pending' or suggestion.get('decision')!='include' or not b:
        return None
    actions=[f"{a['owner']} — {a['recommendation']}" for a in b['actions']]
    dates=[f"{d['type']} {d['date']}" for d in b['dates'] if d.get('date')]
    return dict(x,level=b['impact'],line=', '.join(b['business_lines']),summary=b['summary'],
                owner='AI analysis',action='\n'.join(filter(None,[b['business_implication'],*actions])),
                event=', '.join(dates),deadline='Unverified',assessment=None)


def preview(c, cfg, only=None, filters=None):
    import json
    from datetime import date,timedelta
    filters=filters or {}
    kind=filters.get('kind')
    if kind or 'start' in filters or 'end' in filters:
        kind=kind or 'Date Range'
        if kind not in ('Daily Digest','Weekly Digest','High Impact Alerts','Date Range'):
            raise ValueError('Unknown digest format')
        try:
            end=date.fromisoformat(filters.get('end',''))
            if 'start' in filters or kind=='Date Range':
                start=date.fromisoformat(filters.get('start',''))
            elif kind=='High Impact Alerts':
                start=date.min
            else:
                start=end-timedelta(days=6 if kind=='Weekly Digest' else 0)
        except (ValueError,TypeError,OverflowError):
            raise ValueError('Choose valid start and end dates.')
        if start>end:
            raise ValueError('Start date must be on or before end date.')
    c.execute("""create table if not exists mail_push(
        item text primary key, batch text, stamp text, state text)""")
    used = {r[0] for r in c.execute("select item from mail_push where state!='Failed'")}
    items = []
    for row in c.execute('select payload from notices'):
        x = json.loads(row[0])
        if only and (x['id']!=only or x['status']!='Approved'):
            continue
        if kind and not str(start)<=x['day']<=str(end):
            continue
        x=digest_notice(x)
        if not x or (kind=='High Impact Alerts' and x['level']!='High'):
            continue
        content=[x.get(k) for k in ('id','hash','day','title','level','line','summary','owner','action','deadline','event','url')]
        if x.get('assessment'):content.append(x['assessment'])
        item = digest(json.dumps([cfg['to'].lower(),content]))
        if item not in used:
            items.append((item,x))
    items.sort(key=lambda pair: (['High','Medium','Low'].index(pair[1]['level']),pair[1]['day'],pair[0]))
    groups = {}
    for _,x in items:
        a=x.get('assessment')
        impact=f"Urgency: {a['urgency']} | Impact: {', '.join(a['impacts'])}" if a else ''
        key = (x['day'],' '.join(x['title'].lower().split()),x['level'],x['line'],
               x['summary'],x['owner'],x['action'],x.get('deadline') or 'Unverified',x.get('event',''),impact)
        groups.setdefault(key,(x['title'],[]))[1].append(f"{x['reg']} {x['url']}")
    parts = ['GUM | Internal use only | Regulatory updates']
    if any(x['status']=='Pending' for _,x in items):
        parts.append('AI analysis is unreviewed. Verify details against the linked originals.')
    for (day,_,level,line,summary,owner,action,deadline,event,impact),(original,links) in groups.items():
        parts.append('\n'.join([f'{day} | {level} | {line}',original,summary,
            *([impact] if impact else []),
            f'{owner} — {action}',f'Effective / event: {event or "Unverified"}',
            f'Response deadline: {deadline}',*links]))
    keys = [k for k,_ in items]
    subject = f'GUM | Regulatory updates ({len(groups)})'
    if kind:
        period=f'{start} to {end}' if start!=end else str(end)
        subject=f'GUM | {kind} | {period}'
    body = '\n\n'.join(parts) if items else ''
    token = digest(cfg['sender']+cfg['to']+subject+body+''.join(keys))
    history = [dict(r) for r in c.execute("""select stamp,state,count(*) as n from mail_push
        group by batch order by max(rowid) desc limit 6""")]
    return dict(ready=cfg['ready'],auto=cfg['auto'],recipient=cfg['to'] if cfg['ready'] else '',
                count=len(keys),subject=subject,body=body,token=token,history=history),keys


def deliver(db, now, token=None, only=None, filters=None):
    cfg = destination(settings(), filters)
    if only and not cfg['auto']:
        return 'Disabled'
    if not cfg['ready']:
        raise ValueError('Configure SMTP first.')
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        draft,keys = preview(c,cfg,only,filters)
        if not only and token!=draft['token']:
            raise ValueError('The digest changed. Preview it again.')
        if not keys:
            return 'Empty'
        batch = os.urandom(16).hex()
        c.executemany('insert or replace into mail_push values(?,?,?,?)',
                      [(key,batch,now(),'Sending') for key in keys])
    try:
        state = transmit(cfg,draft)
    except Exception:
        state = 'Failed'
    with db() as c:
        c.execute('update mail_push set state=?,stamp=? where batch=?',(state,now(),batch))
        c.execute("insert into events values(?,?,?,?)",(now(),only or 'mail',f'Email · {state} · {len(keys)} notices',''))
    return state
