"""Harness-only dispatch. Native receives just an isolated /testbed. No labels enter model calls."""
import json,sys,types,logging
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run as r
from agent import ENV,PYTHON
load=lambda f:json.loads(f.read_text())
dispatch=load(HERE/'dispatch.json')
views=load(HERE/'views.json')
def setup(slots,group,phase,arms='A',jobs=3):
    r.root=HERE/phase/group
    r.output=r.root/'outputs'
    r.output.mkdir(parents=True,exist_ok=True)
    r.args=types.SimpleNamespace(arms=arms,group=group,jobs=jobs,split='lite',tag='double01')
    r.folders={(v['iid'],v['sid']):r.root/s for s,v in dispatch.items() if s in slots and v['name'][0]==group}
    return r.prepare()
from eval_pipeline import task_state
from mutation_pipeline import docker_runner
from featurebench.harness.container import exec_run_with_timeout as original
def state_command(container,command,timeout=None,**kwargs):
    return original(container,command,timeout=max(600,timeout or 0),**kwargs)
def copy_command(container,command,timeout=None,**kwargs):
    if 'cp -r /root/my_repo/* /testbed/' in command:timeout=1500
    return original(container,command,timeout=timeout,**kwargs)
task_state.exec_run_with_timeout=state_command
docker_runner.exec_run_with_timeout=copy_command
from eval_pipeline.stages.stage3_proof_execution import _factory_oracle_code_error
import ast
import hashlib
