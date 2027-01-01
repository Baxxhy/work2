"""Replay-based admission. A model label alone cannot produce a gain."""
import ast,re
from collections import Counter
from evidence import digest,clean,compact,checks,valid

LABELS=('Allowed','Forbidden','Unknown')
EXPECT={'Allowed':'P','Forbidden':'R'}

def facts(row):
    return {k:clean(v) if isinstance(v,str) else v for k,v in row.items()
            if k in ('args','after','calls','out','throws')}

def match(row):
    return digest(clean(compact(facts(row))))

def usable(row):
    return (row.get('calls',0)>0 and not row.get('bind') and row.get('v') in ('P','R')
            and not any(x[0] in ('ImportError','ModuleNotFoundError','NameError','UnboundLocalError')
                        for x in row.get('throws',[])))

def resolve(contract, answers, key):
    matches=[a for a in answers if a['id']==key]
    if len(matches)!=1:return None
    a=matches[0]
    if not a['reason'].strip() or contract.quotes.get(a['obligation'])!=a['quote']:return None
    return a

def probe_fault(observation):
    """A failed secondary consumer cannot establish a target violation.

    Even a legitimate TypeError in a consumer is conservatively withheld.
    The exception text belongs to the secondary probe, not a target oracle.
    """
    effect=observation.get('effect')
    return bool(effect and re.search(
        r'\b(?:AttributeError|TypeError|ImportError|ModuleNotFoundError|NameError|UnboundLocalError|FileNotFoundError)\b',
        str(effect)))

class Bank:
    def __init__(self,contract):
        self.contract=contract
        self.entries=[]

    def add(self, raw, answers):
        groups={}
        for w in raw:
            a=resolve(self.contract,answers,w['id'])
            if probe_fault(w.get('observation',{})):
                a=dict(label='Unknown',quote=self.contract.get()['requirement'],
                       obligation=None,reason='Secondary probe exception; target semantics unresolved')
            elif not a or not w['stable'] or a.get('label') not in LABELS:
                a=dict(label='Unknown',quote=self.contract.get()['requirement'],
                       obligation=None,reason='Unstable, unobserved or unsupported adjudication')
            w.update(adjudication=dict(a),obligation_id=a['obligation'])
            groups.setdefault(w['fingerprint'],[]).append(w)
        for group in groups.values():
            if len({w['adjudication']['label'] for w in group})>1:
                for w in group:w['adjudication'].update(label='Unknown',reason='Conflicting judgments')
        self.entries.extend(raw)

    def export(self):
        return {label.lower()+'_witnesses':[w for w in self.entries if w['adjudication']['label']==label]
                for label in LABELS}

def hard_checks(source):
    tree=ast.parse(source)
    result=[]
    for n in ast.walk(tree):
        if isinstance(n,ast.Call):
            if isinstance(n.func,ast.Name) and n.func.id=='AssertionError':continue
            name=getattr(n.func,'id',getattr(n.func,'attr','')).lower()
            if not name.startswith(('assert','fail','expect','raises','warns')):continue
        elif not isinstance(n,(ast.Assert,ast.Raise)):continue
        result.append((ast.dump(n),n.lineno,ast.unparse(n)))
    return result

def additions(old,new):
    remaining=Counter(k for k,_,_ in hard_checks(old))
    added={}
    for k,line,text in hard_checks(new):
        if remaining[k]:remaining[k]-=1
        else:added['c'+str(len(added))]=dict(line=line,expression=text)
    return added

def decide(contract,bank,before,after,added,support,run):
    reasons=[]
    if not valid(run) or run.get('capped') or any(not usable(x) for x in run['rows']):
        reasons.append('execution')
    fixed=[];regressed=[];covered=set();prior=set();links={}
    for key in added:
        a=resolve(contract,support,key)
        if not a or a['supported'] is not True:reasons.append('unsupported '+key)
        else:links[key]=a['obligation']
    for w in bank.entries:
        key=w['id']
        expected=EXPECT.get(w['adjudication']['label'])
        if not expected:continue
        prev,now=before[key],after[key]
        clause=w['obligation_id']
        if prev['v']==expected and prev['checks']:prior.add(clause)
        if now['v']!=expected:
            reasons.append('witness '+key)
            if prev['v']==expected:regressed.append(key)
        elif prev['v'] in ('P','R') and prev['v']!=expected:
            fixed.append(key)
        if now['v']==expected and any(oid==clause and added[k]['line'] in now['checks']
                                       for k,oid in links.items()):
            covered.add(clause)
    gain=sorted(covered-prior)
    if not (fixed or gain):reasons.append('no verified gain')
    return dict(adopt=not reasons,reasons=reasons,fixed=fixed,regressed=regressed,
                new_coverage=gain,links=links,before=before,after=after)
