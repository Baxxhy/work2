"""Stream DBLP XML dump. Keep 2026 titles and source keys, then filter conference families."""
import sys, re, gzip, html, csv, collections, pathlib, hashlib
here=pathlib.Path(__file__).resolve().parent
mapping=dict(x.split('=') for x in '''
PPoPP=ppopp FAST=fast DAC=dac HPCA=hpca MICRO=micro SC=sc ASPLOS=asplos ISCA=isca ATC=usenix EuroSys=eurosys HPDC=hpdc
SIGCOMM=sigcomm MobiCom=mobicom INFOCOM=infocom NSDI=nsdi
CCS=ccs EUROCRYPT=eurocrypt S&P=sp CRYPTO=crypto USENIX-Security=uss NDSS=ndss
PLDI=pldi POPL=popl FSE=sigsoft SOSP=sosp OOPSLA=oopsla ASE=kbse ICSE=icse ISSTA=issta OSDI=osdi FM=fm
SIGMOD=sigmod KDD=kdd ICDE=icde SIGIR=sigir VLDB=vldb STOC=stoc SODA=soda CAV=cav FOCS=focs LICS=lics
MM=mm SIGGRAPH=siggraph VR=vr VIS=visualization AAAI=aaai NeurIPS=nips ACL=acl CVPR=cvpr ICCV=iccv ICML=icml ICLR=iclr
CSCW=cscw CHI=chi UbiComp=huc UIST=uist WWW=www RTSS=rtss'''.split())
streams={v:k for k,v in mapping.items()}
streams.update({'ase':'ASE','fse':'FSE','usenixsec':'USENIX-Security','atc':'ATC','ubicomp':'UbiComp','vis':'VIS','pacmse':'FSE'})
journals={'pacmse':'FSE','pacmmod':'SIGMOD','pvldb':'VLDB','imwut':'UbiComp','pacmcgit':'SIGGRAPH','tog':'SIGGRAPH','tvcg':'VIS','pacmhci':'CSCW','pacmpl':'PLDI'}
rx=re.compile(r'\b(?:test (?:oracles?|generat\w*|adequacy|cases?|suites?|assertions?|inputs?|repair|evolution|selection|amplification|synthesis|intention|specification|smells?)|unit[- ]test\w*|testing (?:llms?|code|agents?|software|programs?)|assertion (?:generation|synthesis|inference|repair)|specification[- ](?:guided|driven|based)|program specifications?|requirements? (?:validation|formalization|testing|traceability)|(?:property[- ]based|mutation|metamorphic|negative|differential|regression|software|automated|requirements?[- ]based) testing|bug reproduction|fault localization|test[- ]driven|(?:agent\w* |llm\w* )?failure attribution|counterexample[- ]guided|self[- ]confirm\w*|code (?:judges?|verification|evaluation)|oracle (?:problem|quality|generation)|misguided assertions?|execution feedback|postconditions?|program (?:repair|verifiers?))\b',re.I)
def extract(dump,dest):
    # DBLP uses adjacent XML elements; split on root record closing tags.
    rx_end=re.compile(br'</(?:article|inproceedings|proceedings|book|incollection|phdthesis|mastersthesis|www|data|person)>')
    def val(r,name):
        m=re.search('<'+name+'(?: [^>]+)?>(.*?)</'+name+'>',r,re.S)
        return html.unescape(re.sub(r'<[^>]*>','',m[1])).strip() if m else ''
    with gzip.open(dump,'rb') as f,open(dest,'w') as out:
        write=csv.writer(out,delimiter='\t').writerow;tail=b''
        while chunk:=f.read(4*1024**2):
            *blocks,tail=rx_end.split(tail+chunk)
            for block in blocks:
                if b'<year>2026</year>' not in block or b'key="' not in block:continue
                key=block.split(b'key="',1)[1].split(b'"',1)[0].decode('latin1')
                if not key.startswith(('conf/','journals/')):continue
                r=block.decode('latin1')
                title=val(r,'title')
                if title:write([key,val(r,'booktitle') or val(r,'journal'),val(r,'number'),title,val(r,'ee')])
        assert len(tail)<1000
def find(k,b,issue):
    typ,code=k.split('/')[:2]
    if typ=='conf':
        if code=='fse' and 'software' not in b.lower():return
        return streams.get(code)
    if code=='pacmpl':
        return next((x for x in ['OOPSLA','PLDI','POPL'] if x in issue.upper()),None)
    if code=='pacmhci' and 'CSCW' not in issue.upper():return
    return journals.get(code)
def screen(src):
    seen=set();n=collections.Counter();hits=collections.Counter()
    with open(src) as f,open(here/'matches.tsv','w') as out:
        w=csv.writer(out,delimiter='\t');w.writerow(['venue_family','stream','title','record','ee'])
        for k,b,num,t,url in csv.reader(f,delimiter='\t'):
            v=find(k,b,num)
            if not v or 'mdpi.' in url:continue
            key=(v,re.sub(r'\W','',t).lower())
            if key in seen:continue
            seen.add(key);n[v]+=1
            if rx.search(t):
                w.writerow([v,b,t,'https://dblp.org/rec/'+k,url]);hits[v]+=1
    with open(here/'venues.tsv','w') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(['venue_family','conf_key','indexed','candidates'])
        for v,k in mapping.items():w.writerow([v,k,n[v],hits[v]])
    print(len(mapping),len(n),n.total(),hits.total(),set(mapping)-set(n))
if __name__=='__main__':
    if len(sys.argv)>2:extract(sys.argv[2],sys.argv[1])
    screen(sys.argv[1])
