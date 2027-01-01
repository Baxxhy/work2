"""Link planning obligations to real case IDs. No benchmark labels, scores or reference code."""
import hashlib
import json
import re

def compact(x):
    return json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True)
def digest(x):
    return hashlib.sha256((x if isinstance(x,str) else compact(x)).encode()).hexdigest()
def clean(s):
    return re.sub(r' at 0x[a-fA-F0-9]+',' at <addr>',s)
def valid(run):
    if run.get('error') or not run.get('rows'):return False
    for x in run['rows']:
        if x['v'] not in ('P','R'):return False
        if x['v']=='R' and (x.get('bind') or (run.get('traceable') and not x.get('calls'))):
            return False
    return True
def anchor(R,contract):
    notes=[]
    for item in contract['obligations']:
        quote=item['quote'].strip()
        if quote not in R:quote=quote.strip('“”‘’"')
        if not (quote and quote in R):continue
        if any(c['quote']==quote and c['must']==item['must'] for c in notes):continue
        notes.append({**item,'quote':quote,'id':f'O{len(notes)+1}'})
    if not notes:notes=[dict(id='O1',quote=R,must=R,contrast='Test the stated behavior under contrasting applicable conditions.')]
    return {**contract,'obligations':notes}

def checklist(contract,proposal,prior=()):
    # Preserve every verifiable item across replans, even if omitted in a later reply.
    obligations={a['id']:a for a in contract['obligations']}
    items=list(prior)
    seen={(x['obligation'],x['stimulus'],x['expect']) for x in items}
    def add(key,stim,expect):
        triple=key,stim.strip(),expect.strip()
        if key not in obligations or triple in seen or not triple[1] or not triple[2]:return
        items.append(dict(id=f'S{len(items)+1}',obligation=key,stimulus=triple[1],expect=triple[2]))
        seen.add(triple)
    for a in proposal['scenes']:
        add(a['obligation'],a['stimulus'],a['expect'])
    for key,c in obligations.items():
        if not any(s['obligation']==key for s in items):
            add(key,c['contrast'] or c['quote'],c['must'] or c['quote'])
    return items

def checks(row):
    return bool(row.get('checks') or row.get('caught') or row.get('guards'))
def reached(row,run):
    # Native code and descriptors need not emit a Python trace. Do not turn missing
    # instrumentation into a verdict about the implementation.
    return bool(row.get('calls') or not run.get('traceable'))
def evidence(run,author=False):
    rows=run.get('rows',[])
    facts={'entry':run.get('entry',''),'outcomes':''.join(r['v']for r in rows),
           'capped':bool(run.get('capped')),'cases':[]}
    if author:
        if run.get('error'):facts['error']=run['error'][-830:]
        if run.get('untaken'):facts['unobserved_arms']=run['untaken']
    for x in rows:
        rec={'i':x['i'],'v':x['v'],'args':clean(x['args'])[:480],'calls':x.get('calls',0)}
        for f in ['checks','caught','guards','path_id','exception','raised_from','bind']:
            if x.get(f):rec[f]=x[f]
        if x.get('out'):rec['out']=clean(x['out'][0])[:420]
        if x.get('throws'):rec['throws']=x['throws'][-1:]
        if x['v']!='P' and x.get('failure'):
            # No code lines from repository tracebacks to the reviewer.
            rec['failure']=x['failure'][-600:] if author else x['failure'].strip().splitlines()[-1][:360]
        if author and x.get('path') and (x['i']==0 or x['v']!='P'):rec['via']=x['path'][:6]
        if x['i']>=10 and x['v']=='P':
            rec['args']=rec['args'][:180]
            if 'out' in rec:rec['out']=rec['out'][:180]
        facts['cases'].append(rec)
    return facts

def diagnose(run):
    rows=run.get('rows',[])
    flags=[]
    if not valid(run):flags.append('execution_error')
    if not any(reached(x,run) for x in rows):flags.append('entry_unobserved')
    if not any(checks(x) for x in rows):flags.append('checks_unobserved')
    if len(rows)==1:flags.append('one_stimulus')
    elif len(rows)<4:flags.append('few_stimuli')
    if rows and all(x.get('bind') for x in rows):flags.append('inspect_binding')
    if any(x['v']=='R' and not reached(x,run) for x in rows):flags.append('pre_call_rejection')
    if any(x['v']=='R' and x.get('bind') for x in rows):flags.append('binding_error_rejection')
    if any(x['v']=='R'for x in rows):flags.append('investigate_rejection')
    if len(rows)>1 and len({x.get('path_id','')for x in rows})==1 and rows[0].get('path_id'):
        flags.append('same_traced_path')
    return flags

def deltas(old,new):
    """Observable differences only. A different repr or path is not a quality label."""
    def stim(x):
        return clean(x['args'])
    def path(x):
        return x.get('path_id') or None
    inputs={stim(x) for x in old['rows']}
    paths={path(x) for x in old['rows']}
    changed={(stim(x),x['v']) for x in old['rows']}
    return dict(new_inputs=[x['i'] for x in new['rows'] if stim(x) not in inputs],
                new_paths=[x['i'] for x in new['rows'] if path(x) and path(x) not in paths],
                changed_outcomes=[x['i'] for x in new['rows'] if stim(x) in inputs and (stim(x),x['v']) not in changed],
                changed_entry=new.get('entry')!=old.get('entry'))
