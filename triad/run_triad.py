"""Run the official Lite evaluation using the authenticated host CLI and offline containers."""
import os
from pathlib import Path
import subprocess
import sys

project = Path(__file__).resolve().parent.parent
os.chdir(project)
sys.path[:0] = [str(project), str(project / "SC-align")]
os.environ.pop("DOCKER_CONTEXT", None)
os.environ["DOCKER_HOST"] = "unix:///run/mutate-docker.sock"
os.environ["HF_HUB_OFFLINE"] = "1"
assert subprocess.check_output(["docker","info","--format","{{.DockerRootDir}}"],text=True).strip()=="/root/lby-docker"
from docker.models.containers import ContainerCollection
from featurebench.harness.container import copy_to_container
from eval_pipeline.stages import stage2_baseline_execution as stage2
from eval_pipeline.run import main
from mutation_pipeline.docker_runner import MutationDockerRunner

cli = Path('/root/.codex/packages/standalone/releases/0.167.2-x86_64-unknown-linux-musl/bin/codex')
model = "gpt-6-luna"
wheel_dir = project/"local-runner/lite-wheels"
version = subprocess.check_output([cli,"--version"],text=True).strip()

# Scope these integrations to this one pipeline process.
native_run = ContainerCollection.run
def offline_run(self, image, *args, **kwargs):
    kwargs["network_mode"]="none"
    kwargs.setdefault("volumes", {})[str(cli.resolve())]={"bind":"/opt/sg-codex","mode":"ro"}
    container=native_run(self,image,*args,**kwargs)
    container.reload()
    assert container.attrs["HostConfig"]["NetworkMode"]=="none"
    return container
ContainerCollection.run=offline_run
stage2.BaselineExecutor._start_egress=lambda self, baselines: None

native_replay=MutationDockerRunner.run_factory_oracle
def offline_replay(self,container,*args,**kwargs):
    rc,abi=container.exec_run(["/opt/miniconda3/envs/testbed/bin/python","-c","import sys;print('cp%d%d'%sys.version_info[:2])"])
    if rc: raise RuntimeError("testbed Python unavailable")
    wheel=next(wheel_dir.glob("coverage-7.8.2-"+abi.decode().strip()+"-*.whl"))
    dest="/tmp/"+wheel.name
    copy_to_container(container,str(wheel),dest)
    rc,out=container.exec_run(["/opt/miniconda3/envs/testbed/bin/python","-m","pip","install","--no-index","--no-deps",dest])
    if rc: raise RuntimeError(out.decode()[-1000:])
    return native_replay(self,container,*args,**kwargs)
MutationDockerRunner.run_factory_oracle=offline_replay

from triad_adapter import NativeCodex

def adapter(baseline_cfg,agent_env_vars,max_steps=None):
    assert baseline_cfg.name=="local_codex" and baseline_cfg.model==model
    return NativeCodex("local_codex",model,version,{}, {},max_steps=max_steps)
stage2._create_adapter=adapter

out=Path(os.environ["SPEC_INTERFACE_OUT"])
out.mkdir(parents=True,exist_ok=True)
config=out/"config.toml"
config.write_text((project/"config_eval.toml").read_text()+f'\n[eval_pipeline.baseline.local_codex]\nadapter="codex"\nagent_config="codex"\nmodel="{model}"\ntool_version="{version}"\n')
config.chmod(0o600)
assert version == "codex-cli 0.167.2"
args=["--config-path",str(config),"--baseline","local_codex","--mutation-output","data/full_set.jsonl","--output-dir",str(out),"--harness-form","factory_oracle","--egress","api_only","--n-concurrent","4"]
if len(sys.argv)>1:
    args+=sys.argv[1:]
else:
    args+=["--stages","1","2","3","4","5"]
sys.argv=[sys.argv[0],*args]
main()
