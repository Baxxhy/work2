"""Offline bidirectional diagnostic only. Never used as a generation rule."""
from archive import *
from scope import save
import time
k='G007'
codes=read('results/code1/'+k+'.json')
original="kwargs.get('format', False)"
inv=original.replace('False','True')
assert codes['A'].count(original)==codes['C'].count(inv)==2
d={'breakA':codes['A'].replace(original,inv),'restoreC':codes['C'].replace(inv,original)}
for c in d.values():compile(c,'ablation','exec')
save('results/code3/'+k+'.json',d,True)
save('results/freeze3.json',dict(time=time.time(),tasks={k:dict(sha={a:sha(c) for a,c in d.items()})}),True)
