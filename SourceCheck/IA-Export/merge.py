import csv,sys,datetime,pathlib,shutil,subprocess
from urllib.parse import urlsplit
base=pathlib.Path(__file__).resolve().parents[2]
src=base/'V2'
if not sys.argv[1:]:sys.exit('Drag exported CSV files onto Import.cmd')
rows={}
for f in [src/'IA.csv',*sys.argv[1:]]:
 with open(f,encoding='utf-8-sig',newline='') as stream:
  for x in csv.DictReader(stream):
   d,t,u=x['date'],x['title'].strip(),x['url']
   datetime.date.fromisoformat(d)
   if not u.startswith('https://www.ia.org.hk/') or urlsplit(u).hostname!='www.ia.org.hk' or not t or t[0] in '=+-@':raise ValueError('Invalid row')
   rows[u]=(d,t,u)
out=base/('IA-Preview-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
out.mkdir()
for f in ['monitor.py','evidence.py','template.html','notes.json','snapshot.json','evidence.json']:shutil.copy2(src/f,out/f)
with (out/'IA.csv').open('w',encoding='utf-8-sig',newline='') as fp:
 w=csv.writer(fp)
 w.writerow(['date','title','url'])
 w.writerows(sorted(rows.values(),reverse=True))
print('IA unique URLs:',len(rows),out)
subprocess.run([sys.executable,'monitor.py'],cwd=out,check=True)
print(out/'Live.html')
