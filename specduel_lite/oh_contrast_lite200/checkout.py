"""Remote: build exactly one code state. Only visible source and NL inputs reach retrieval."""
import sys,os,json,subprocess,contextlib
from pathlib import Path
from types import SimpleNamespace
import worker as w
from worker import sha
os.umask(0o077)
CACHE=Path(os.environ['RIPR_CACHE'])
CLI=Path(json.loads((CACHE/'machine.json').read_text())['cli'])
HOST=json.loads((CACHE/'machine.json').read_text())['host']
def checkruntime():
    stamp=json.loads(Path('runtime_lock.json').read_text())
    for f,dig in stamp['sha256'].items():
        assert sha(CLI.with_name(f).read_bytes())==dig
    assert subprocess.check_output([CLI,'--version'],text=True).strip()=='codex-cli '+stamp['cli']
    subprocess.run([CLI,'login','status'],check=True)
    sys.path.append(str(CACHE))
    import openai_codex
    assert openai_codex.__name__=="openai_codex"
    return dict(host=HOST,model=stamp['model'],effort=stamp['effort'],version=stamp['cli'])
@contextlib.contextmanager
def setup(job):
    assert job['iid']+'\t'+job['sid'] in (w.BENCH/'data/lite_set.tsv').read_text().splitlines()
    assert job['gold'] and job['side'] in 'GM' and bool(job['patch'])==(job['side']=='M')
    os.environ.pop('DOCKER_CONTEXT',None)
    os.environ.update(DOCKER_HOST=w.SOCKET, HF_HUB_OFFLINE='1')
    sys.path[:0]=[str(w.BENCH),str(w.BENCH/'SC-align'),str(w.BENCH/'.bootstrap/FeatureBench')]
    from eval_pipeline import task_state
    from featurebench.harness.container import exec_run_with_timeout as run
    from mutation_pipeline.docker_runner import MutationDockerRunner
    task_state.exec_run_with_timeout=lambda c,command,timeout=None,**kw:run(c,command,timeout=max(timeout or 0,600),**kw)
    runner=MutationDockerRunner()
    client=runner._container_manager.client
    client.api.timeout=1500
    tag,image=job['image']
    assert client.info()['DockerRootDir']==w.ROOT and client.images.get(tag).id==image
    task=SimpleNamespace(schema_version=3,mask_patch=job['mask'],gold_patch=job['gold'])
    spec=SimpleNamespace(spec_id=job['sid'],mutant_patch=job['patch'])
    build=w.load_build(image)
    with w.isolated(client,job,'dotfiles') as c:
        hidden=w.check(c,w.DOTFILES)
    with w.isolated(client,job,job['mode']) as c:
        w.restore(c,hidden,build,run)
        ok,err=task_state.prepare_task_code_state(c,runner,task,target_state='mutant' if job['patch'] else 'gold',
            surviving_spec=spec if job['patch'] else None,restore_test_with_reverse_patch=False,
            remove_pristine_copy=True)
        if not ok:raise RuntimeError(err)
        w.check(c,'test ! -e /testbed/.git && test ! -e /tmp/mutation_patch.diff')
        yield c

def backend():
    import shutil
    sys.path.append(str(CACHE))
    os.environ['PATH']=str(CLI.parent)+':'+os.environ['PATH']
    assert CLI.resolve()==Path(shutil.which('codex')).resolve()
    if HOST!='local':
        port='7892' if HOST=='qmx' else '18088'
        proxy='http://127.0.0.1:'+port
        os.environ.update({k:proxy for k in ('HTTPS_PROXY','HTTP_PROXY','http_proxy','https_proxy')})
        os.environ.update(NO_PROXY='localhost,127.0.0.1',no_proxy='localhost,127.0.0.1')
    from transport import Session
    return Session

def inventory(job):
    import docker
    meta=checkruntime()
    client=docker.DockerClient(base_url=w.SOCKET,timeout=70)
    assert client.info()['DockerRootDir']==w.ROOT
    assert (CACHE/'rg').is_file()
    ready=[]
    for tag,expected in job['images']:
        try:
            if client.images.get(tag).id==expected:
                if expected in w.BUILDS:
                    if not (CACHE/'build'/expected.split(':')[1]/'ready.json').exists():continue
                ready.append(expected)
        except docker.errors.ImageNotFound:
            pass
    import importlib.metadata as im
    versions={p.metadata['Name'].lower().replace('_','-'):p.version for p in im.distributions(path=[os.environ['OH_DEPS']])}
    subset=[versions['openhands-sdk'],versions['openhands-tools']]
    assert len(ready)>0
    return dict(meta,oh=subset,images=ready,cpu=os.cpu_count(),free_gib=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))//1048576,driver=sha((w.BENCH/'SC-align/eval_pipeline/factory_oracle_driver.py').read_bytes()),guide=sha((w.BENCH/'SC-align/factory_oracle_harness_guide.md').read_bytes()))
if __name__=='__main__':
    with contextlib.redirect_stdout(sys.stderr):
        r=inventory(json.load(sys.stdin))
    print(json.dumps(r))
