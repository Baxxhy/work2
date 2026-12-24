import contextlib
import hashlib
import json
import os
from pathlib import Path
import select
import socket
import subprocess
import tempfile
import threading
import time

from eval_pipeline.adapters.codex import CodexAdapter
from featurebench.harness.container import copy_to_container

HERE = Path(__file__).resolve().parent
CLI = Path('/root/.codex/packages/standalone/releases/0.167.2-x86_64-unknown-linux-musl/bin/codex')
PYTHON = "/opt/miniconda3/envs/testbed/bin/python"

import logging
import random
import re
import traceback
from eval_pipeline.models import BaselineResult, SpecCertificate
import prompts
import method
def checked(container, argv):
    rc, data = container.exec_run(argv)
    if rc:
        raise RuntimeError(data.decode(errors="replace")[-1500:])
    return data

@contextlib.contextmanager
def native_client(container, tmp):
    pid = container.attrs["State"]["Pid"]
    checked(container, ["mkdir", "-p", str(tmp)])
    checked(container, ["rmdir", str(tmp)])
    checked(container, ["ln", "-s", "/testbed", str(tmp)])
    container.exec_run(["/opt/sg-codex","exec-server","--listen","ws://127.0.0.1:19871"],
                       environment={"PATH":"/opt/miniconda3/envs/testbed/bin:/opt/miniconda3/bin:/usr/local/bin:/usr/bin:/bin"},detach=True)
    relay = tmp / "relay"
    relay.write_text(f"#!/bin/sh\nexec nsenter -t {pid} -n socat STDIO TCP4:127.0.0.1:19871\n")
    relay.chmod(0o700)
    # socat inherits a pre-bound port, avoiding collisions across concurrent specs.
    with socket.socket() as listener:
        listener.bind(("127.0.0.1",0))
        listener.listen()
        port=listener.getsockname()[1]
        stop=threading.Event()
        def forward():
            while not stop.is_set():
                if not select.select([listener],[],[],0.3)[0]: continue
                conn,_=listener.accept()
                subprocess.Popen([str(relay)], stdin=conn,stdout=conn,stderr=subprocess.DEVNULL)
                conn.close()

        thread=threading.Thread(target=forward,daemon=True)
        thread.start()
        try:
            yield f"ws://127.0.0.1:{port}"
        finally:
            stop.set()
            thread.join(4)


def dump(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2))


def message(raw):
    messages=[]
    clean=True
    for line in raw.splitlines():
        try:
            e=json.loads(line)
        except ValueError:
            continue
        if not isinstance(e,dict) or e.get('type') not in ('item.started','item.completed'):continue
        item=e.get('item',{})
        if item.get('type')=='agent_message' and e['type']=='item.completed':
            messages.append(item.get('text',''))
        if item.get('type') not in ('agent_message','reasoning'):clean=False
    if clean and messages:
        try:return json.loads(re.sub(r'(^\s*\x60{3}(?:json)?\s*|\s*\x60{3}\s*$)','',messages[-1]))
        except ValueError:pass
    return None


class Session:
    """One shared item budget, fresh context each phase. Model programs only run in testbed."""
    def __init__(self,adapter,container,tmp,url,folder,timeout):
        self.adapter=adapter
        self.container=container
        self.tmp=tmp
        self.url=url
        self.folder=folder
        self.attempts=[]
        self.left=adapter.max_steps or 80
        self.until=time.monotonic()+(timeout or 2700)

    def ask(self,phase,prompt,cap,seconds,blind=False):
        cap=min(self.left,cap)
        if cap<=0 or time.monotonic()>=self.until:return None
        logging.info("Triad %s %s budget %d",self.folder.name,phase,cap)
        (self.folder/(phase+'.txt')).write_text(prompt)
        cmd=[str(CLI),"exec","--ignore-user-config","--ephemeral","--skip-git-repo-check",
             "--json","-m",self.adapter.model,"-s","read-only" if blind else "danger-full-access",
             "--disable","plugins","--disable","multi_agent","-c",'web_search="disabled"',"-C",str(self.tmp),"-"]
        env=dict(os.environ,CODEX_EXEC_SERVER_URL=self.url)
        start=time.monotonic()
        deadline=min(self.until,start+seconds)
        raw=bytearray()
        partial=b''
        used=0
        limited=False
        with tempfile.TemporaryFile() as inp, (self.folder/(phase+'.jsonl')).open('wb') as log:
            inp.write(prompt.encode());inp.seek(0)
            proc=subprocess.Popen(cmd,cwd=self.tmp,env=env,stdin=inp,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            try:
                while time.monotonic()<deadline:
                    if not select.select([proc.stdout],[],[],0.5)[0]:continue
                    data=os.read(proc.stdout.fileno(),65536)
                    if not data:break
                    raw.extend(data)
                    log.write(data)
                    log.flush()
                    *lines,partial=(partial+data).split(b'\n')
                    for line in lines:
                        try:event=json.loads(line)
                        except (ValueError,UnicodeError):continue
                        if isinstance(event,dict) and event.get('type')=='item.completed':
                            kind=event.get('item',{}).get('type')
                            if kind!='reasoning':used+=1
                            if blind and kind not in ('reasoning','agent_message'):limited=True
                    if limited or (used>=cap and not blind):
                        limited=True
                        break
            finally:
                if limited or time.monotonic()>=deadline:
                    proc.terminate()
                try:proc.wait(8)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
                proc.stdout.close()
        raw=raw.decode(errors='replace')
        self.left-=max(used,1)
        record=self.adapter._attempt_record(len(self.attempts)+1,resumed=False,resume_of_session=None,
            resume_rejected=False,exit_code=proc.returncode,duration=time.monotonic()-start,raw_output=raw,
            llm_errors=self.adapter._detect_llm_errors(raw))
        record.update(phase=phase,items=used,cap_or_tool_stop=limited)
        self.attempts.append(record)
        return message(raw) if blind and not limited else None

    def read(self,path):
        rc,data=self.container.exec_run(['timeout','5','head','-c','512000',path])
        if rc:return None
        try:return json.loads(data)
        except (ValueError,UnicodeError):return None

    def replay(self,name,code,probes):
        result=None
        if code and probes:
            self.adapter._write_file_to_container(self.container,(HERE/'replay.py').read_text(),'/tmp/sg_replay.py')
            self.adapter._write_file_to_container(self.container,json.dumps(dict(code=code,probes=probes)),'/tmp/sg_input.json')
            path='/tmp/replay_'+name+'.json'
            rc,logs=self.container.exec_run(['timeout','-k','5','100',PYTHON,'/tmp/sg_replay.py',
                                           '/tmp/sg_input.json',path],workdir='/testbed',
                                           environment={'PYTHONHASHSEED':'0','MPLBACKEND':'Agg'})
            (self.folder/(name+'.log')).write_bytes(logs[-12000:])
            if not rc:result=self.read(path)
        if not isinstance(result,dict) or not isinstance(result.get('rows'),dict):
            result=dict(rows={},errors=['missing certificate/probes or failed diagnostic process'])
        dump(self.folder/(name+'.replay.json'),result)
        return result

    def capture(self,name,sid,frozen=None):
        obj=self.read('/tmp/eval_output.json')
        plan=self.read('/tmp/triad_probes.json')
        if not isinstance(plan,list):plan=[]
        cert=None
        if isinstance(obj,dict) and isinstance(obj.get('certificates'),dict) and set(obj['certificates'])=={sid}:
            data=obj['certificates'][sid]
            if isinstance(data,dict) and isinstance(data.get('code'),str) and data['code'].strip():
                cert=SpecCertificate(description=str(data.get('description','')),code=data['code'])
        dump(self.folder/(name+'.certificate.json'),obj)
        dump(self.folder/(name+'.proposed.json'),plan)
        if frozen:
            plan=frozen+[p for p in plan if isinstance(p,dict) and p not in frozen and
                         not any(isinstance(q,dict) and q.get('index')==p.get('index') and
                                 q.get('rule')==p.get('rule') for q in frozen)]
        plan=plan[:12]
        dump(self.folder/(name+'.probes.json'),plan)
        return cert,plan

    def grade(self,name,text,contract,rules,report,skip):
        seed=random.Random(text+name).getrandbits(32)
        items,mapping=method.blind(report,seed,skip)
        dump(self.folder/(name+'.permutation.json'),mapping)
        if not items:return {}
        prompt=prompts.referee(text,contract,rules,items)
        grades=method.restore(mapping,self.ask(name,prompt,4,240,True))
        if not grades and self.left>4:
            grades=method.restore(mapping,self.ask(name+'-retry',prompt,3,240,True))
        # Conflicting judgments of indistinguishable rows are not admissible evidence.
        groups={}
        for item in items:
            k=mapping[item['qid']]
            key=json.dumps({f:v for f,v in item.items() if f!='qid'},sort_keys=True)
            groups.setdefault(key,[]).append(k)
        for group in groups.values():
            if len({(grades[k]['label'],grades[k]['applies']) for k in group if k in grades})>1:
                for k in group:grades.pop(k,None)
        return grades


class NativeCodex(CodexAdapter):
    def run(self,container,task,prompt_text,timeout,*,resume_from=None):
        start=time.monotonic()
        container.reload()
        assert container.attrs["HostConfig"]["NetworkMode"]=="none"
        target,=task.surviving_specs
        sid=target.spec_id
        text=target.spec['text']
        contract=target.case_contract or ""
        stem=task.instance_id+"_"+sid
        folder=Path(os.environ["SPEC_INTERFACE_AUDIT"])/stem
        folder.mkdir(parents=True,exist_ok=True,mode=0o700)
        with tempfile.TemporaryDirectory(prefix="sg-native-") as temp:
            tmp=Path(temp)
            # The reference code is not masked. No mapping or patch is copied to generation.
            with native_client(container,tmp) as url:
                session=Session(self,container,tmp,url,folder,timeout)
                chosen=None
                reason='no submission'
                try:
                    initial=prompts.initial(text,contract)
                    rules=method.ground(text,session.ask("01-rules",initial,3,150,True))
                    if not rules:
                        rules=method.ground(text,session.ask("01-rules-retry",initial,3,150,True))
                    if not rules:
                        rules=[dict(id='r1',quote=text,trigger='per requirement',allow='as stated',
                                    violate='contradiction',free='unstated details')]
                        (folder/'unparsed-rules').touch()
                    dump(folder/'rules.json',rules)
                    session.ask("02-draft",prompts.construct(prompt_text,rules),38,1050)
                    draft,plan=session.capture("02",sid)
                    chosen=draft
                    reason='draft'
                    a=session.replay('02',draft.code if draft else '',plan)
                    grades=session.grade('03-review',text,contract,rules,a,[])
                    diag=method.diagnose(a,rules,grades)
                    dump(folder/'03-grades.json',grades)
                    dump(folder/'03-diagnosis.json',diag)
                    frozen=plan if a['rows'] else []
                    cap=min(36,max(0,session.left-4))
                    if cap:
                        prompt=prompts.revise(prompt_text,rules,a,diag,grades,len(frozen),cap)
                        for phase,review in (('04-revise','05-review'),('06-recover','07-review')):
                            if not cap:break
                            session.ask(phase,prompt,cap,900 if phase.startswith('04') else 420)
                            revision,newplan=session.capture(phase[:2],sid,frozen)
                            if not revision:break
                            b=session.replay(phase[:2],revision.code,newplan)
                            extra=session.grade(review,text,contract,rules,b,a['rows'])
                            panel={**grades,**extra}
                            dump(folder/(review[:2]+'-grades.json'),panel)
                            dump(folder/(review[:2]+'-diagnosis.json'),method.diagnose(b,rules,panel))
                            use,why=method.select(a,b,rules,panel)
                            if not draft:
                                use,why=True,'only submission'
                            reason=(phase if use else 'draft')+': '+why
                            dump(folder/(review[:2]+'-choice.json'),dict(use=use,reason=why))
                            if use:
                                chosen=revision
                                break
                            if phase.startswith('06') or not method.retry(why,session.left):break
                            cap=min(16,session.left-3)
                            prompt=prompts.recover(prompt_text,rules,a,diag,grades,frozen,draft.code,why,b,cap)
                except Exception:
                    detail=traceback.format_exc()
                    (folder/'exception.txt').write_text(detail)
                    logging.error("Triad %s %s",stem,detail)
                    if not chosen:
                        chosen,_=session.capture("recovery",sid)
                        reason='recovery'
                raw='\n'.join(rec['raw_output'] for rec in session.attempts)
                evidence=dict(reason=reason,steps_left=session.left,model=self.model,version=self.tool_version,
                    image=container.image.id,chosen_sha256=hashlib.sha256(chosen.code.encode()).hexdigest() if chosen else None,
                    phases=[{k:v for k,v in rec.items() if k!='raw_output'} for rec in session.attempts])
                dump(folder/'decision.json',evidence)
                return BaselineResult(instance_id=task.instance_id,baseline=self.name,model=self.model,
                    tool_version=self.tool_version,raw_output=raw,certificates={sid:chosen} if chosen else {},
                    cost=self._cost_from_stream(raw) or {},wall_time_seconds=round(time.monotonic()-start,2),
                    llm_errors=self._detect_llm_errors(raw),completed_normally=bool(chosen),
                    attempts=session.attempts)
