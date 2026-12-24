"""Supplement DBLP with public venue programs. python -B supplement.py <directory containing *.pub>."""
import csv,sys,html,re,json,collections
from pathlib import Path
from scan import rx,here
sources=json.loads((here/'programs.json').read_text())
folder=Path(sys.argv[1])
pages=json.loads((here/'pages.json').read_text())
def titles(v,source):
    if v in ('ICML','NeurIPS'):
        for p in json.loads(source)['results']:
            yield p['name'],'https://'+v.lower()+'.cc'+p['virtualsite_url'],p.get('paper_url','')
    if v in ('ASE','ISSTA'):
        for t,track in re.findall(r'data-event-modal="[^"]+">([^<]+)</a></strong><div class="prog-track">([^<]+)',source):
            if track.lower()=='research papers':yield html.unescape(t),sources[v],''
    if v=='RTSS':
        for body in re.findall('<li class="mb-2 ps-3">(.*?)</li>',source,re.S):
            t=re.sub('<[^>]+>','',body.split('<small')[0].split('<br>')[0]).strip()
            if len(t)>16:yield html.unescape(t),sources[v],''
    if v=='MobiCom':
        for t,url in re.findall(r'^- \[(.+?)\]\(([^)]+)\)',source,re.M):yield t,sources[v],url
with (here/'additional.tsv').open('w') as add,(here/'coverage.tsv').open('w') as cov:
    writer=csv.writer(add,delimiter='\t');view=csv.writer(cov,delimiter='\t')
    writer.writerow(['venue_family','title','program','link'])
    view.writerow(['venue_family','screened','hits','coverage','index'])
    for row in csv.DictReader((here/'venues.tsv').open(),delimiter='\t'):
        v=row['venue_family']
        if int(row['indexed']):
            view.writerow([v,row['indexed'],row['candidates'],'DBLP 2026 相关题录流','https://dblp.org/xml/'])
            continue
        src=folder/(v+'.pub')
        if src.exists() and v in ('ICML','NeurIPS','ASE','ISSTA','RTSS','MobiCom'):
            unique={re.sub(r'\W','',t).lower():(t,program,url) for t,program,url in titles(v,src.read_text())}
            count=0
            for t,program,url in unique.values():
                if rx.search(t):
                    writer.writerow([v,t,program,url]);count+=1
            if unique:
                view.writerow([v,len(unique),count,'第三方题录，存在漏收' if v=='MobiCom' else '会议公开程序或研究轨',sources[v]])
                continue
        note={'ATC':'2025 为最后一届','ICCV':'非举办年'}.get(v,pages.get(v,'题录不完整'))
        view.writerow([v,'','',note,sources[v]])
n=list(csv.DictReader((here/'coverage.tsv').open(),delimiter='\t'))
print(len(n),sum(bool(z['screened']) for z in n),sum(int(z['screened'] or 0) for z in n),sum(int(z['hits'] or 0) for z in n))
