"""Run in the extracted folder. Rebuild the dated offline replay and verify diagnostics."""
import csv,sys,runpy,json
from pathlib import Path
from collections import Counter
from evidence import validate,extract
sys.argv=['monitor.py','2026-12-18','--offline','--compare']
m=runpy.run_path('monitor.py')
rows=m['rows']
assert len({x[3] for x in rows})==len(rows)==49
assert Counter(x[5] for x in rows)==dict(High=3,Medium=10,Low=36)
assert sum(bool(x[8]['quote']) for x in rows)==7
for x in rows:
 if x[1]=='AMCM' and ' – ' in x[2]:
  assert x[2].split(' – ')[0].lower() in x[6].lower()
 assert len(x[6].split())>=6 and 'mPFA' not in x[6],x
def load(f):
 with open(f+'.csv',encoding='utf8') as fp:return list(csv.DictReader(fp))
def score(examples,predict):
 counts=Counter()
 for e in examples:
  p=predict(e)!='Low'
  label=('T' if p==(e['reference']=='review') else 'F')+('P' if p else 'N')
  counts[label]+=1
  if label.startswith('F'): print(label,e['url'])
 return counts
print('Baseline',score(load('review'),lambda e:e['v1']))
print('Adjusted replay',score(load('review'),lambda e:next(x[5] for x in rows if x[3]==e['url'])))
assert score(load('challenge'),lambda e:m['before_sfc']('SFC',e['title'],e['url'])[1])==dict(TP=1,FN=2,TN=7)
print('First SFC challenge: 1 TP, 2 FN, 7 TN')
for name,reg in [('earlier','MPFA'),('challenge','SFC')]:
 print(name,score(load(name),lambda e:m['classify'](reg,e['title'],e['url'])[1]))
body='The new service opens on 5 October for all eligible members of the scheme.'
assert validate(dict(summary=body,quote=body),body)
for obj in [dict(summary=body.replace('5','9'),quote=body),dict(summary=body,quote=body.replace('5','7'))]:
 try:validate(obj,body)
 except ValueError:continue
 raise AssertionError('unguarded output')
assert 'Regulatory update monitor' in extract(Path('PRD.pdf').read_bytes(),True)
assert 764-(2*2*65+65+24.5+160+26+84.5)==144
print('PASS')
