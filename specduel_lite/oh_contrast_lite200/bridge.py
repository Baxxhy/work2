"""Expose OpenHands' Action schemas as native, synchronous model function calls.

The app server has no builtin terminal, file editor, MCP or browser. It returns
requests to this bridge. Only OpenHands can validate them, execute an action,
or continue after an observation. The helper roles have a different client.
"""
import json, queue, threading, time, uuid
from transport import Session, Reply, MODEL_ID, MODEL_EFFORT

def text_of(msg):
    return '\n'.join(x.text for x in msg.content if hasattr(x,'text'))

FIELDS=dict(input='inputTokens',output='outputTokens',cached='cachedInputTokens',reasoning='reasoningOutputTokens')

def schema_for(tool):
    s=tool.action_type.model_json_schema()
    defs=s.pop('$defs',{})
    def expand(x):
        if isinstance(x,list):return [expand(y) for y in x]
        if not isinstance(x,dict):return x
        if '$ref' in x:return expand(defs[x['$ref'].split('/')[-1]])
        # Schema annotations named title/default are optional. User properties of
        # those names (notably TaskTracker.title) must always be preserved.
        return {k:({a:expand(b) for a,b in v.items()} if k=='properties' else expand(v))
                for k,v in x.items() if k not in ('title','default')}
    return dict(name='oh_'+tool.name,description=tool.description[:3200],
                inputSchema=expand(s),deferLoading=False)

class NativeBridge:
    def __init__(self,record,clock):
        self.record=record
        self.clock=clock
        self.steps=0
        self.pending=None
        self.thread=None
        self.watching=False
        self.closed=False
        self.requests=queue.Queue()
        self.cost={k:0 for k in FIELDS}
        self.session=Session(self.handle)
        self.client=self.session.client
        self.inferences=0

    def handle(self,method,params):
        if self.closed or method!='item/tool/call' or not params or params.get('tool') not in getattr(self,'allowed',()):
            self.record('transport_denied',method=method,tool=(params or {}).get('tool'))
            return dict(success=False,contentItems=[dict(type='inputText',text='Unavailable.')])
        ack=queue.Queue()
        self.requests.put(('call',params,ack))
        try:
            answer,ok=ack.get(timeout=1100)
        except queue.Empty:
            answer,ok='OpenHands executor timed out',False
        return dict(success=ok,contentItems=[dict(type='inputText',text=answer)])

    def start(self,messages,tools):
        desc=[schema_for(t) for t in tools if t.name in ('terminal','file_editor','locate_and_probe',
                                                            'challenge_test','task_tracker','finish','think')]
        self.allowed={t['name'] for t in desc}
        for k in ['oh_terminal','oh_file_editor','oh_locate_and_probe','oh_challenge_test','oh_task_tracker','oh_finish']:
            if k not in self.allowed:raise RuntimeError(f'{k} missing in {self.allowed}')
        system='\n'.join(text_of(m) for m in messages if m.role=='system')
        if not system:raise ValueError('OpenHands system prompt absent')
        system+='\nOnly use the provided oh_ functions. They are OpenHands tools. When oh_finish succeeds end the turn immediately.'
        setup=self.client.request('thread/start',dict(cwd=self.session.wd.name,model=MODEL_ID,modelProvider='openai',
            ephemeral=True,approvalPolicy='never',config=self.session.config,sandbox='read-only',environments=[],
            dynamicTools=desc,developerInstructions=system),response_model=Reply)
        assert setup.model==MODEL_ID and setup.modelProvider=='openai'
        self.thread=setup.thread['id']
        self.record('native_handshake',tools=sorted(self.allowed),system=system,model=setup.model,effort=MODEL_EFFORT)

    def watch(self,tid):
        text=''
        try:
            while True:
                event=self.client.next_turn_notification(tid)
                kind=event.method
                if kind not in ('item/completed','thread/tokenUsage/updated','turn/completed'):continue
                data=event.payload.model_dump(mode='json',by_alias=True)
                if kind=='item/completed':
                    item=data['item']
                    if item['type']=='agentMessage':
                        text=item['text']
                        self.record('model_text',text=text)
                    elif item['type'] not in ('userMessage','reasoning','contextCompaction','dynamicToolCall','plan'):
                        self.record('unrecognized_item',item_type=item['type'])
                        if item['type'] in ('commandExecution','fileChange','mcpToolCall'):
                            raise RuntimeError('unexpected built-in execution')
                elif kind=='thread/tokenUsage/updated':
                    total=data['tokenUsage']['total']
                    if total:
                        delta={k:total.get(key,0)-self.cost[k] for k,key in FIELDS.items()}
                        if any(d<0 for d in delta.values()):raise RuntimeError('nonmonotonic model usage')
                        self.cost={k:total.get(key,0) for k,key in FIELDS.items()}
                        if sum(delta.values()):
                            self.inferences+=1
                            self.record('usage',role='test',step=self.steps,**delta)
                else:
                    turn=data['turn']
                    if turn['status']!='completed':raise RuntimeError(str(turn.get('error'))[:580])
                    self.requests.put(('end',text,None))
                    return
        except Exception as exc:
            self.requests.put(('fault',str(exc)[:650],None))

    def begin(self,text):
        self.record('user_message',text=text)
        tid=self.client.turn_start(self.thread,text,dict(model=MODEL_ID,effort=MODEL_EFFORT)).turn.id
        self.watching=True
        threading.Thread(target=self.watch,args=(tid,),daemon=True).start()

    def observe_status(self,ref,failed):
        # Preserve OpenHands' typed error flag even when the observation is long.
        if self.pending and self.pending[0].get('callId')==ref:
            self.pending[0]['failed_observation']=bool(failed)

    def reply(self,text,ok=True):
        params,q=self.pending
        if params.get('failed_observation'):
            ok=False
            if params['tool']=='oh_terminal' and 'No previous running command' in text:
                text+='\nTerminal is idle. Send the next nonempty command or choose another tool.'
        self.record('function_observation',call=params.get('callId'),tool=params['tool'],ok=ok,text=text)
        q.put((text or 'Completed without output',ok))
        self.pending=None

    def decision(self,messages,tools):
        if self.thread is None:self.start(messages,tools)
        self.steps+=1
        if self.pending:
            ref=self.pending[0]['callId']
            observations=[m for m in messages if m.role=='tool' and m.tool_call_id==ref]
            answer='\n'.join(text_of(m) for m in observations)
            if not answer:
                answer='\n'.join(text_of(m) for m in messages[-2:] if m.role in ('tool','user'))
            self.reply(answer or 'Invalid request. Check the tool parameter schema.',bool(answer) and not answer.startswith('Error validating tool'))
        if not self.watching:
            self.begin(next((text_of(m) for m in reversed(messages) if m.role=='user'),'Continue with the task.'))
        for attempt in range(3):
            kind,p,q=self.requests.get(timeout=310)
            if kind=='call':
                self.pending=(p,q)
                tool=p['tool'].removeprefix('oh_')
                args=p.get('arguments') or {}
                if isinstance(args,str):args=json.loads(args)
                call=p.get('callId') or uuid.uuid4().hex
                p['callId']=call
                self.record('function_call',tool=tool,step=self.steps,arguments=args,call=call)
                return tool,args,call
            self.watching=False
            if kind=='end':
                return 'finish',{'message':p or 'Done'},uuid.uuid4().hex
            self.record('model_stream_error',message=p)
            if attempt==2:raise RuntimeError(p)
            time.sleep(3+5*attempt)
            self.begin('Resume the same OpenHands task after a transport interruption. Inspect the existing files before any changes.')
        raise AssertionError()

    def finish(self):
        if self.pending:self.reply('OpenHands finished. End your reply now. No more tools.')
        deadline=time.monotonic()+42
        while self.watching:
            try:kind,p,q=self.requests.get(timeout=max(.1,deadline-time.monotonic()))
            except queue.Empty:
                self.record('stream_close_timeout')
                break
            if kind=='call':
                q.put(('OpenHands has stopped. Do not call further tools.',False))
                if time.monotonic()>deadline:break
            else:
                self.watching=False
                if kind=='fault':self.record('model_stream_error',message=p)

    def close(self):
        self.closed=True
        try:self.finish()
        finally:self.session.close()
