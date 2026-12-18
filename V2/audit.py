import csv,json
from collections import Counter
ref={x['url']:x for x in csv.DictReader(open('review.csv',encoding='utf8'))}
rows=json.load(open('snapshot.json',encoding='utf8'))
assert len(rows)==len(ref)==49
for reg in ['MPFA','IA','AMCM','SFC','All']:
 subset=[x for x in rows if x[1]==reg or reg=='All']
 print(reg,Counter(x[5] for x in subset),Counter(ref[x[3]]['finding'] for x in subset))
for x in rows:
 a=ref[x[3]]
 predicted=x[5]!='Low'
 actual=a['reference']=='review'
 assert a['finding']==('T' if predicted==actual else 'F')+('P' if predicted else 'N')
 assert x[5]==a['v1']
