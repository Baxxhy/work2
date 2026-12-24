"""Compare public inputs and files BEFORE running. No evaluation labels or witness enter generation."""
import hashlib
import json
import sys
from pathlib import Path
import jinja2
import prompts

HERE=Path(__file__).resolve().parent
PIN={
    'data/lite_set.tsv':'e14afe4d0f487160597fc2500095d3de1de9d098c772543dd81c3bf8450c1515',
    'data/full_set.jsonl':'fbd42660d3fa1dd47a7adfd2461318e54aecf437181419995c374229f92bbf5c',
    'SC-align/eval_pipeline/prompts/baseline_factory_oracle_task.j2':'05c3b30ab7ed8d5f507430a1b61e25636150aaf18c158c8f14650ad4aaaa4498',
    'SC-align/eval_pipeline/stages/stage2_baseline_execution.py':'1a84d7511b152753016f159b16825b6e271e57a2b9124a8f6fc6684a2b2870a0',
}


def preflight(root):
    for path,digest in PIN.items():
        assert hashlib.sha256((root/path).read_bytes()).hexdigest()==digest,path
    subset=[tuple(l.strip().split('\t')) for l in (root/'data/lite_set.tsv').read_text().splitlines()
            if l.strip() and not l.startswith('#')]
    assert len(subset)==len(set(subset))==100
    env=jinja2.Environment(loader=jinja2.FileSystemLoader(root/'SC-align/eval_pipeline/prompts'))
    template=env.get_template('baseline_factory_oracle_task.j2')
    matched={}
    with (root/'data/full_set.jsonl').open() as src:
        for row in map(json.loads,src):
            sid=row['spec']['spec_id']
            key=(row['instance_id'],sid)
            if key not in subset:continue
            assert key not in matched
            spec={f:row['spec'][f] for f in ('spec_id','category','text')}
            contract=spec['case_contract']=row['proof']['case_contract']
            assert isinstance(contract,str) and contract
            base=[template.render(spec=spec,max_agent_steps=80,reference_is_mutant=m,previous_violations=[]) for m in [False,True]]
            assert base[0]!=base[1]
            g,m=[prompts.construct(b,[]) for b in base]
            assert g==m and contract in g and spec['text'] in g
            assert 'run without error against the provided implementation' not in g
            matched[key]=hashlib.sha256((prompts.initial(spec['text'],contract)+g).encode()).hexdigest()
    assert set(matched)==set(subset)
    print(json.dumps(dict(files=PIN,identical_prompt_skeletons=len(matched),
                     public_input_hashes={'/'.join(k):matched[k] for k in subset}),indent=2))


if __name__=='__main__':
    preflight(Path(sys.argv[1]) if len(sys.argv)>1 else HERE.parent)
