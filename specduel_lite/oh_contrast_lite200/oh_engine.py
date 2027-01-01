"""OpenHands Agent & Conversation. Only the model transport is substituted."""
import json,os,re,shlex,shutil,tempfile,contextlib,time,traceback,threading
from pathlib import Path, PurePosixPath
from pydantic import Field
from openhands.sdk import Agent, Conversation, LLM, Message
from openhands.sdk.llm.message import MessageToolCall
from openhands.sdk.llm.llm_response import LLMResponse
from openhands.sdk.tool import Tool, ToolExecutor, register_tool, Action, Observation, ToolDefinition
from openhands.tools.terminal import TerminalTool, TerminalAction, TerminalObservation, TerminalExecutor
from openhands.tools.file_editor import FileEditorTool, FileEditorAction, FileEditorObservation
from openhands.tools.file_editor.impl import FileEditorExecutor
from openhands.tools.task_tracker import TaskTrackerTool
from litellm.types.utils import ModelResponse
from bridge import NativeBridge
from sandbox import ENV
from worker import SOCKET
from transport import MODEL_ID

# One process and one Conversation per checkout. OpenHands may deep-copy the LLM.
_BRIDGE=None
STEPS=80
class LocalModel(LLM):
    def generate(self,messages,**kwargs):
        name,args,uid=_BRIDGE.decision(messages,kwargs['tools'])
        call=MessageToolCall(id=uid,name=name,arguments=json.dumps(args),origin='completion')
        return LLMResponse(message=Message(role='assistant',content=[],tool_calls=[call]),
                           metrics=self.metrics.get_snapshot(),raw_response=ModelResponse(model=self.model))

class LocateAction(Action):
    hints:str=Field(default='',description='Relevant public action, API spellings or clues to check. Start with a short semantic query.')
    probe:str=Field(default='',description='Optional runnable Python scenario to execute in the offline checkout.')
class ChallengeAction(Action):
    focus:str=Field(default='',description='Obligation, unresolved behavior or change to verify on /tmp/cert.py.')
class LocateObservation(Observation):pass
class ChallengeObservation(Observation):pass
class LocateAndProbeTool(ToolDefinition[LocateAction,LocateObservation]):
    @classmethod
    def create(cls,conv_state,**params):return [cls(**params)]
class ChallengeTestTool(ToolDefinition[ChallengeAction,ChallengeObservation]):
    @classmethod
    def create(cls,conv_state,**params):return [cls(**params)]

class Service(ToolExecutor):
    def __init__(self,logic):self.logic=logic
    def __call__(self,action,conversation=None):
        loc=isinstance(action,LocateAction)
        cls=LocateObservation if loc else ChallengeObservation
        try:
            out=self.logic.locate(action.hints,action.probe) if loc else self.logic.challenge(action.focus)
            return cls.from_text(text=json.dumps(out,ensure_ascii=False,separators=(',',':')))
        except Exception as e:
            self.logic.record('tool_error',location=loc,error=traceback.format_exc()[-1400:])
            return cls.from_text(text=f'Insufficient evidence: {str(e)[:450]}. Inspect setup and retry if useful.',is_error=True)

class ContainerEditor(ToolExecutor):
    """Run the upstream editor on an isolated one-file buffer, never a host path supplied by the model."""
    def __init__(self,box,tmp):
        self.box=box
        self.buffer=Path(tmp)/'edit-buffer'
        self.editor=FileEditorExecutor(workspace_root=tmp)
    def __call__(self,action,conversation=None):
        try:
            p=PurePosixPath(action.path)
            if '..' in p.parts or not p.is_absolute() or len(p.parts)<3 or p.parts[1] not in ('testbed','tmp'):
                raise ValueError('Absolute paths under /testbed or /tmp only.')
            if action.command!='view' and p.parts[1]!='tmp':raise ValueError('The checkout is read-only for editing.')
            rc,data=self.box.run(['bash','-c','test -f "$1" && head -c 2000001 -- "$1"','file',str(p)],12)
            if not rc:
                if len(data)>2000000:raise ValueError('Large file. Read a range using the terminal.')
                self.buffer.write_text(data)
            elif self.buffer.exists():self.buffer.unlink()
            if rc and action.command!='create':raise ValueError('Not a regular file. Use terminal for directory navigation.')
            ret=self.editor(action.model_copy(update={'path':str(self.buffer)}))
            text='\n'.join(getattr(x,'text','') for x in ret.content).replace(str(self.buffer),str(p))
            if not ret.is_error and action.command!='view':
                self.box.write_file(str(p),self.buffer.read_text())
            return FileEditorObservation.from_text(text=text,command=action.command,path=str(p),is_error=ret.is_error)
        except Exception as e:
            return FileEditorObservation.from_text(text=str(e)[:320],command=action.command,path=action.path,is_error=True)

def docker_terminal(tmp,box):
    # The host launches only this fixed argv. All model commands go to the container PTY.
    assert box.c.attrs['HostConfig']['NetworkMode']=='none'
    script=Path(tmp)/'inside'
    args=[shutil.which('docker'),'-H',SOCKET,'exec','-it','-w','/testbed']
    for k,v in dict(ENV,PATH='/tmp:'+ENV['PATH'],PAGER='cat',HISTFILE='/dev/null',TERM='dumb').items():
        args.extend(['-e',k+'='+v])
    args+=[box.c.id,'/bin/bash','--noprofile','--norc','-i']
    script.write_text('#!/bin/sh\nexec '+shlex.join(args)+'\n')
    script.chmod(0o700)
    term=TerminalExecutor(working_dir=tmp,terminal_type='subprocess',shell_path=str(script),no_change_timeout_seconds=60)
    res=term(TerminalAction(command='pwd; command -v python; command -v rg'))
    data='\n'.join(getattr(x,'text','') for x in res.content)
    if '/testbed' not in data or '/opt/miniconda3/envs/testbed/bin/python' not in data:
        term.close()
        raise RuntimeError('Terminal is not in the offline worktree: '+data[:580])
    return term

def build_tools(logic,tmp,terminal):
    service=Service(logic)
    tools=[]
    for cls,action,obs,executor,description in [
        (TerminalTool,TerminalAction,TerminalObservation,terminal,
         'Run bash in the persistent offline /testbed terminal, Python and rg are on PATH. Use the terminal for repository exploration, probes, executions and writing /tmp files. An empty command is only for a still-running command, never after completion or a different tool.'),
        (FileEditorTool,FileEditorAction,FileEditorObservation,ContainerEditor(logic.box,tmp),
         'Inspect absolute /testbed and /tmp files or create, insert and str_replace files under /tmp. The submission module is /tmp/cert.py.'),
        (LocateAndProbeTool,LocateAction,LocateObservation,service,
         'Use once after initial repository exploration, before drafting. Retrieve candidates, trace callers and identify behavior ownership, plan and run contrasting input probes in the actual checkout. Include precise symbol clues.'),
        (ChallengeTestTool,ChallengeAction,ChallengeObservation,service,
         'Run /tmp/cert.py over all fresh cases. Cross your inputs and checks with independent alternative inputs and checks. Inspect actual paths, disagreements and coverage. Use before finishing, and after each substantive revision.')]:
        register_tool(cls.__name__,cls(action_type=action,observation_type=obs,description=description,executor=executor))
        tools.append(Tool(name=cls.__name__))
    tools.append(Tool(name=TaskTrackerTool.name))
    return tools

def run(logic,bridge_factory=NativeBridge,terminal_factory=docker_terminal):
    global _BRIDGE
    def event(e):
        typ=type(e).__name__
        name=getattr(e,'tool_name',None)
        if typ=='ObservationEvent' and hasattr(_BRIDGE,'observe_status'):
            _BRIDGE.observe_status(e.tool_call_id,e.observation.is_error)
        logic.record('oh_event',event=typ,tool=name,ref=getattr(e,'tool_call_id',None))
        if typ=='ObservationEvent' and name in ('terminal','file_editor'):
            logic.capture(name)
    with tempfile.TemporaryDirectory(prefix='oh-one-') as tmp,contextlib.ExitStack() as stack:
        terminal=terminal_factory(tmp,logic.box)
        stack.callback(terminal.close)
        tools=build_tools(logic,tmp,terminal)
        _BRIDGE=bridge_factory(logic.record,time.monotonic)
        stack.callback(_BRIDGE.close)
        llm=LocalModel(model='openai/'+MODEL_ID,usage_id='test',max_input_tokens=128000,max_output_tokens=8192)
        agent=Agent(llm=llm,tools=tools,system_prompt=logic.system(),include_security_risk_prediction=False,include_action_summary=False)
        conv=Conversation(agent=agent,workspace=tmp,visualizer=None,max_iteration_per_run=STEPS,callbacks=[event])
        stack.callback(conv.close)
        msg=logic.begin()
        for i in range(4):
            left=STEPS-_BRIDGE.steps
            if left<=0:break
            conv.max_iteration_per_run=left
            conv.send_message(msg)
            conv.run()
            _BRIDGE.finish()
            logic.capture('stop')
            msg=logic.stop_feedback()
            logic.record('stop',status=str(conv.state.execution_status),steps=_BRIDGE.steps,feedback=msg)
            if not msg:break
        logic.record('model_total',steps=_BRIDGE.steps,inferences=_BRIDGE.inferences,cost=_BRIDGE.cost)
        return logic.finalize()
