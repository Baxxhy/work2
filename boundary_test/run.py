"""Run beside the original benchmark on its experiment host."""
import argparse
import concurrent.futures
import datetime
import fcntl
import hashlib
import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path

from agent import generate
from api import MODEL, EFFORT, PROFILE, VERSION, LIMIT, DEADLINE, dump, Unavailable
from sample import HERE, SEED, select

ROOT = HERE.parent
os.umask(0o077)
os.chdir(ROOT)
os.environ.pop("DOCKER_CONTEXT", None)
os.environ.update(DOCKER_HOST="unix:///run/mutate-docker.sock", HF_HUB_OFFLINE="1",
                  HF_HOME=str(ROOT/".bootstrap/huggingface"))
sys.path[:0] = [str(ROOT), str(ROOT/'SC-align'), str(ROOT/'.bootstrap/FeatureBench')]
from docker.models.containers import ContainerCollection
from featurebench.harness.container import copy_to_container
from eval_pipeline.config import InferConfigLoader, load_eval_config_from_toml, BaselineConfig, load_hf_metadata
from eval_pipeline.adapters.base import EvalBaselineAdapter
from eval_pipeline.models import BaselineResult, SpecCertificate
from eval_pipeline.pipeline import EvalPipeline, TaskAssembler, ProofExecutor, DifferentialAnalyzer, MetricsReporter
from eval_pipeline.stages import stage2_baseline_execution as stage2
from mutation_pipeline.docker_runner import MutationDockerRunner

native_run = ContainerCollection.run
native_replay = MutationDockerRunner.run_factory_oracle


def offline(self, image, *args, **kwargs):
    kwargs['network_mode'] = 'none'
    return native_run(self, image, *args, **kwargs)


def with_wheel(self, container, *args, **kwargs):
    python = "/opt/miniconda3/envs/testbed/bin/python"
    rc, abi = container.exec_run([python, "-c", "import sys;print('cp%d%d'%sys.version_info[:2])"])
    if rc:
        raise RuntimeError('missing testbed')
    wheel = next((ROOT/'local-runner/lite-wheels').glob('coverage-7.8.2-'+abi.decode().strip()+'-*.whl'))
    dest = '/tmp/'+wheel.name
    copy_to_container(container, str(wheel), dest)
    rc, _ = container.exec_run([python,'-m','pip','install','--no-index','--no-deps',dest])
    if rc:
        raise RuntimeError('missing offline coverage')
    return native_replay(self, container, *args, **kwargs)


def result(iid, sid, arm, code):
    certs = {sid:SpecCertificate('Native requirement test',code)} if code else {}
    return BaselineResult(iid, arm, MODEL, VERSION, 'native', certs, {}, 0,
                          completed_normally=bool(certs))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(folder, arm):
    return json.loads((folder/arm/'done.json').read_text())['code']


class Native(EvalBaselineAdapter):
    def get_install_script(self):
        return ''

    def get_run_command(self, prompt_path):
        raise NotImplementedError

    def enforced_max_steps(self):
        return LIMIT

    def run(self, container, task, prompt_text, timeout, **_):
        spec, = task.surviving_specs
        key = (task.instance_id, spec.spec_id)
        folder = folders[key]
        folder.mkdir(parents=True, exist_ok=True)
        if args.group == 'M':
            assert container.exec_run(['test','!','-e','/root/my_repo'])[0] == 0
        meta = dict(image=container.image.id, key=key, model=MODEL, effort=EFFORT,
                    profile=PROFILE, seed=SEED, limit=LIMIT, deadline=DEADLINE, version=VERSION,
                    hashes={p.name:digest(p) for p in HERE.glob('*.py')}, network='none',
                    date=datetime.datetime.now(datetime.timezone.utc).isoformat())
        dump(folder/('meta-'+args.arms+'.json'), meta)
        def put(data, path):
            self._write_file_to_container(container, data, path)
        code = generate(folder, prompt_text, container, put, args.arms)
        return result(*key, 'A', code)


def prepare():
    assert subprocess.check_output(['docker','info','--format','{{.DockerRootDir}}'], text=True).strip()=='/root/lby-docker'
    ContainerCollection.run = offline
    MutationDockerRunner.run_factory_oracle = with_wheel
    stage2._create_adapter = lambda *a,**kw: Native('A',MODEL,VERSION,{}, {},max_steps=LIMIT)
    loader = InferConfigLoader(ROOT/'config_eval.toml')
    cfg = load_eval_config_from_toml(loader)
    cfg.output_dir = output
    cfg.mutation_output = ROOT/'data/full_set.jsonl'
    cfg.harness_form = 'factory_oracle'
    cfg.stage2_reference_state = 'gold' if args.group=='G' else 'mutant'
    cfg.max_agent_steps = LIMIT
    cfg.spec_subset = list(folders)
    cfg.n_concurrent = args.jobs
    cfg.skip_existing = True
    cfg.baselines = [BaselineConfig(a,MODEL,'codex',VERSION) for a in args.arms]
    assert cfg.control_arm_k == 3 and not cfg.restore_test_with_reverse_patch
    tasks = TaskAssembler(cfg,load_hf_metadata(loader,cfg)).assemble()
    runner = EvalPipeline(cfg,loader)._get_docker_runner()
    return cfg, loader, tasks, runner


def create(cfg, loader, tasks, runner):
    executor = stage2.BaselineExecutor(cfg, loader, runner)
    items = executor._expand_tasks_for_harness(tasks)
    assert len(items) == len(folders)
    def worker(task):
        folder = folders[task.instance_id,task.surviving_specs[0].spec_id]
        folder.mkdir(exist_ok=True,parents=True)
        with (folder/'lock').open('w') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            if all((folder/a/'done.json').exists() for a in args.arms):
                print('cached',folder.name)
                return
            print('start',folder.name)
            for trial in range(3):
                try:
                    res = executor._run_single(task,cfg.baselines[0])
                    if not all((folder/a/'done.json').exists() for a in args.arms):
                        raise RuntimeError('generation incomplete '+res.raw_output[:140])
                    print('finished',folder.name)
                    return
                except Unavailable:
                    raise
                except Exception:
                    if trial == 2:
                        raise
                    logging.exception('setup or infrastructure retry')
                    time.sleep(8)
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(worker,items))


def score(cfg, loader, tasks, runner):
    from dataclasses import replace
    from eval_pipeline.stages.stage3_proof_execution import select_control_mutants, _factory_oracle_result
    from eval_pipeline.models import KIND_INFRA
    from collections import defaultdict
    tasks_by_id = {t.instance_id:t for t in tasks}
    unique = {}
    for arm in args.arms:
        directory = output/arm
        directory.mkdir(exist_ok=True)
        brs = [result(*key,arm,load(folder,arm)) for key,folder in folders.items()]
        path = directory/'frozen.json'
        payload = [b.to_dict() for b in brs]
        if path.exists():
            original = json.loads(path.read_text())
            # Preserve original version on a scorer-only resume. Check every submission byte.
            if [dict(row,tool_version=VERSION) for row in original]!=payload:
                raise RuntimeError('different submissions, choose another tag')
        else:
            dump(path,payload)
        for br in brs:
            if br.certificates:
                sid, = br.certificates
                unique.setdefault((br.instance_id,sid,br.certificates[sid].code),br)
    # Existing smoke or split proofs are reused only for identical same-condition certificates.
    cfg.output_dir = output/'unique'
    cfg.output_dir.mkdir(exist_ok=True)
    worker = ProofExecutor(cfg,runner)
    previous = [root/'score-smoke',root/'score-pilot',root/'score-dev',root/'score-rest']
    if args.tag=='fix' and args.split=='dev':
        previous.append(HERE/'runs/main'/args.group/'score-dev')
    for prev in previous:
        if prev==output:
            continue
        for a in args.arms:
            f = prev/a/'frozen.json'
            if not f.exists():
                continue
            for record in json.loads(f.read_text()):
                for sid,cert in record['certificates'].items():
                    iid = record['instance_id']
                    br = unique.get((iid,sid,cert['code']))
                    if not br or br.baseline!=a or record['model']!=MODEL:
                        continue
                    for base in [prev/a,prev/'unique']:
                        for src in (base/'proof_results'/f'{a}_{MODEL}').glob(f'{iid}_{sid}_*.json'):
                            dst = cfg.output_dir/'proof_results'/src.parent.name/src.name
                            dst.parent.mkdir(exist_ok=True,parents=True)
                            if not dst.exists():
                                os.link(src,dst)
    def certificate_error(output):
        parsed = _factory_oracle_result(output or '') or {}
        error = parsed.get('error') or ''
        return error.startswith('execution_failed:') and 'coverage_save_failed:' not in error
    # Older runs retried deterministic factory errors along with Docker failures.
    # Restore the earliest such official proof verbatim on resume. Never relabel it.
    for src in sorted((cfg.output_dir/'proof_results').glob('*/*.infra*')):
        dest = src.with_suffix('.json')
        if not dest.exists() and certificate_error(json.loads(src.read_text()).get('proof_output')):
            os.link(src,dest)
    combined = defaultdict(list)
    for retry in range(3):
        # Control setup failures can lack control_spec_id in the serialized body.
        # Retain the actual on-disk name when retiring an infrastructure failure.
        for path in (cfg.output_dir/'proof_results').glob('*/*.json'):
            with path.open('rb') as f:
                if b'"infra_error"' not in f.read(1024):
                    continue
            item = json.loads(path.read_text())
            if item.get('kind')==KIND_INFRA and not certificate_error(item.get('proof_output')):
                path.rename(path.with_suffix(f'.infra{retry}-{time.time_ns()}'))
        combined.clear()
        proofs = worker.run_all(tasks,list(unique.values()))
        for item in proofs:
            if item.kind==KIND_INFRA and not certificate_error(item.proof_output):
                state = item.target_state+('_'+item.control_spec_id if item.control_spec_id else '')
                path = worker._result_path(item,item.spec_id,state)
                if path.exists():
                    path.rename(path.with_suffix(f'.infra{retry}-{time.time_ns()}'))
            else:
                combined[item.baseline,item.instance_id,item.spec_id].append(item)
        if all(len(combined[br.baseline,iid,sid])==2+len(select_control_mutants(
               sid,tasks_by_id[iid].surviving_specs,cfg.control_arm_k))
               for (iid,sid,_),br in unique.items()):
            break
    else:
        raise RuntimeError('incomplete proofs')
    for a in args.arms:
        cfg.output_dir = output/a
        cfg.baselines = [BaselineConfig(a,MODEL,'codex',VERSION)]
        brs = [result(*key,a,load(folder,a)) for key,folder in folders.items()]
        proofs = []
        mapping = {}
        for br in brs:
            for sid,cert in br.certificates.items():
                iid = br.instance_id
                source = unique[iid,sid,cert.code].baseline
                mapping[iid+'/'+sid] = source
                proofs.extend(replace(p,baseline=a) for p in combined[source,iid,sid])
        dump(cfg.output_dir/'proof_sources.json',mapping)
        diffs = DifferentialAnalyzer(cfg).analyze(tasks,brs,proofs)
        summary = MetricsReporter(cfg).compute_and_save(tasks,brs,diffs,proof_results=proofs)
        print('scored',args.group,a,len(proofs),summary['counts'])
        from eval_pipeline.models import TARGET_STATE_CONTROL, SEMANTIC_FAILURE_KINDS
        rows = {}
        for (iid,sid), folder in folders.items():
            outcome = next(d.per_spec[sid] for d in diffs if d.instance_id==iid)
            controls = [p for p in proofs if p.instance_id==iid and p.spec_id==sid and p.target_state==TARGET_STATE_CONTROL]
            cross = any(p.kind in SEMANTIC_FAILURE_KINDS for p in controls)
            rows[folder.name] = dict(detect=outcome.missed is False,
                gold=bool(outcome.gold_firing),
                cross=cross, valid=bool(outcome.valid_cert), faith=bool(outcome.valid_cert) and not cross,
                broken=bool(outcome.cert_broken), missing=not outcome.has_certificate,
                gold_kind=outcome.gold_kind, mutant_kind=outcome.mutant_kind, controls=[p.kind for p in controls])
        for k, name in zip(('detect','gold','cross','valid','faith'),('detected','gold_firings','cross_firings','valid','sound')):
            assert sum(row[k] for row in rows.values()) == summary['counts'][name],k
        dump(cfg.output_dir/'metrics.json',rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode',choices=['generate','score'])
    parser.add_argument('group',choices=['G','M'])
    parser.add_argument('split',choices=['smoke','pilot','dev','rest','lite'])
    parser.add_argument('arms',choices=['A','ABCD','AD'])
    parser.add_argument('--jobs',type=int,default=4)
    parser.add_argument('--tag',default='main')
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
    assert args.tag.isalnum()
    root = HERE/'runs'/args.tag/args.group
    output = root/(args.mode+'-'+args.split)
    manifest = (HERE/'split.tsv').read_text()
    assert manifest == select(ROOT/'data/lite_set.tsv')
    assert digest(ROOT/'data/full_set.jsonl')=='fbd42660d3fa1dd47a7adfd2461318e54aecf437181419995c374229f92bbf5c'
    folders = {(iid,sid):root/'audit'/num.zfill(3) for n,line in enumerate(manifest.splitlines())
               for num,iid,sid,split in [line.split('\t')]
               if args.split in ('lite',split) or (args.split=='smoke' and n==0)}
    (create if args.mode=='generate' else score)(*prepare())
