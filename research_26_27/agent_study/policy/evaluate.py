import csv,json,os,warnings
from pathlib import Path
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from policy import choices,select,apply
os.chdir(Path(__file__).parent)
warnings.filterwarnings('ignore',category=SyntaxWarning)
read=lambda s:list(csv.DictReader(open('../'+s+'.csv',encoding='utf-8-sig')))
req={r['id']:r['requirement'] for r in read('routing')}
data=[]
for r in read('checked_prefixes'):
    if r['arm']=='B0' or r['usable']!='1':continue
    folder='native_full_exact' if r['arm']=='B1' else 'native_history_238'
    path=Path('../../../specduel_lite')/folder/'out'/r['slot']/'sdk/lock.json'
    code=json.loads(path.read_bytes())['code']
    if code.count('build_cases')!=1 or 'def build_cases(' not in code:continue
    seq,X=choices(req[r['id']],code)
    if not seq:continue
    d,f=[float(r[t] or 'inf') for t in ['mutant','first_false']]
    base=int(r['status']=='faith')
    y=np.array([int(d<k<=f)-base for k in range(1,len(seq))])
    data.append((r,X,y,code))
print('trainable',len(data))
out=[]
for repo in sorted(set(r['repo'] for r,*_ in data)):
    train=[(X,y) for r,X,y,_ in data if r['repo']!=repo]
    X=np.vstack([x for x,y in train])
    Y=np.concatenate([y for x,y in train])
    W=np.concatenate([np.full(len(y),1/len(y)) for x,y in train])
    for name,n in [('length',3),('conditional',X.shape[1])]:
        model=make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=500))
        model.fit(X[:,:n],Y,logisticregression__sample_weight=W)
        for r,x,y,code in data:
            if r['repo']!=repo or r['arm']!='B1':continue
            k=select(model,x[:,:n])
            if k:apply(code,k)
            out.append(dict(id=r['id'],side=r['side'],repo=repo,policy=name,slot=r['slot'],cap=k or '',delta=y[k-1] if k else 0,detect_lost=int(bool(k and r['mutant'] and int(r['mutant'])>=k)),false_removed=int(bool(k and r['first_false'] and int(r['first_false'])>=k))))
with open('decisions.csv','w') as f:
    w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
for side in 'GM':
    for p in ('length','conditional'):
        a=[x for x in out if x['side']==side and x['policy']==p]
        print(side,p,len(a),sum(bool(x['cap']) for x in a),sum(x['delta']==1 for x in a),sum(x['delta']==-1 for x in a),sum(x['detect_lost'] for x in a),sum(x['false_removed'] for x in a))
