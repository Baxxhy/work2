from snapshot import *
D=read(root.parent/'worker/dispatch.json');meta=read(root/'meta.json')
def find(k):
 v=D[k];i=int(v['name'][1:4])
 if v['split']!='location':return None
 f=meta[v['iid']]['FAIL_TO_PASS'][0]
 t=next((root.parent/'out'/k/'sdk').glob('*/trace.jsonl'))
 cmds=[json.loads(l)['data'].get('item',{}) for l in t.open()]
 cmds=[j for j in cmds if j.get('type')=='commandExecution']
 return (i,v['name'][0],any(f in j['command'] for j in cmds),any(f in (j['aggregatedOutput'] or '') for j in cmds),[j['command'][:140] for j in cmds if f in j['command'] and j.get('exitCode')==0][:2])
with cf.ThreadPoolExecutor(10) as pool:
 out=[v for v in pool.map(find,D) if v];(root/'trace.json').write_text(json.dumps(out))
