"""Build a fresh worker from the previous host's exact provisioned bundle."""
from pathlib import Path
import json,os,sys,hashlib,shutil
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def build(src,dest,host,payload):
    os.umask(0o077)
    pack=json.loads(payload)
    stamp=sha(payload)
    data=read(src/'bundle.json')
    machine=read(src/'machine.json')
    assert machine['host']==host and machine['stamp']==pack['base']
    if dest.exists():
        assert (dest/'locations.json').read_bytes()==payload
        assert (dest/'bundle.json').is_file()
        print('EXISTING',host,stamp)
        return
    tmp=dest.with_name(dest.name+'.staging')
    tmp.mkdir(mode=0o700)
    assert 'machine.json' in data and 'node.py' in data
    for name,digest in data.items():
        assert not Path(name).is_absolute() and '..' not in Path(name).parts and 'results' not in Path(name).parts
        f=tmp/name
        f.parent.mkdir(exist_ok=True,parents=True)
        shutil.copy2(src/name,f)
        assert sha(f.read_bytes())==digest,name
    node=(tmp/'node.py').read_text()
    marker="            assert sha(prompt)==settings['prompts'][s] and c.attrs['HostConfig']['NetworkMode']=='none'"
    assert node.count(marker)==1
    injection="""            assert stage=='sdk'
            location_data=(root/'locations.json').read_bytes()
            assert sha(location_data)==stamp
            entry=json.loads(location_data)['slots'][s]
            assert sha(prompt)==entry['before'] and prompt.count('## Case contract')==1
            prompt=prompt.replace('## Case contract',entry['hint']+'## Case contract',1)
            assert sha(prompt)==entry['after']
"""
    node=node.replace(marker,injection+marker)
    start=node.index('                from eval_pipeline.adapters.codex import CodexAdapter')
    stop=node.index('            else:',start)
    node=node[:start]+'''                from scenario import solve
                draft,code,reason=solve(c,put,path,row['requirement'],entry['hint'],entry['history'],contract,guide.decode())
'''+node[stop:]
    # No CLI or host tool mounts needed by the text-only action protocol.
    node=node[:node.index("        if stage=='sdk':\n            original=")]+node[node.index('        def invoke(work,'):]
    (tmp/'node.py').write_text(node)
    (tmp/'scenario.py').write_text(pack['agent'])
    data['scenario.py']=sha((tmp/'scenario.py').read_bytes())
    (tmp/'locations.json').write_bytes(payload)
    machine['stamp']=stamp
    machine["slots"]=pack["hosts"][host]
    (tmp/"dispatch.json").write_text(json.dumps(pack["dispatch"]))
    data["dispatch.json"]=sha((tmp/"dispatch.json").read_bytes())
    machine['prompts']={s:v['after'] for s,v in pack['slots'].items()}
    (tmp/'machine.json').write_text(json.dumps(machine,sort_keys=True))
    for k in ['node.py','machine.json','locations.json']:data[k]=sha((tmp/k).read_bytes())
    (tmp/'bundle.json').write_text(json.dumps(data,sort_keys=True))
    assert not (tmp/'results').exists()
    tmp.rename(dest)
    print('PROVISIONED',host,stamp,len(pack['slots']),flush=True)
if __name__=='__main__':
    build(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],sys.stdin.buffer.read())
