"""Host-only direct Responses client. No agent runtime, no credentials in the testbed."""
import json
import os
import time
from pathlib import Path

import requests

MODEL = 'gpt-6-luna'
EFFORT = 'medium'
PROFILE = os.getenv('BT_PROFILE', 'login')
LIMIT = 80
DEADLINE = 2400
VERSION = 'bt3'


def dump(path, obj):
    tmp = path.with_suffix('.partial')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1))
    tmp.replace(path)


def endpoint():
    headers = {'Accept': 'text/event-stream'}
    if PROFILE == 'login':
        data = json.loads((Path.home()/'.codex/auth.json').read_text())['tokens']
        url = 'https://chatgpt.com/backend-api/codex/responses'
        headers['ChatGPT-Account-Id'] = data['account_id']
        key = data['access_token']
    elif PROFILE == 'openai':
        url = 'https://api.openai.com/v1/responses'
        key = os.environ['OPENAI_API_KEY']
    else:
        raise ValueError('unknown profile')
    headers['Authorization'] = 'Bearer ' + key
    return url, headers


class Unavailable(Exception):
    pass


def complete(instructions, messages, rec):
    url, headers = endpoint()
    payload = dict(instructions=instructions, model=MODEL, input=messages,
                   store=False, stream=True, reasoning=dict(effort=EFFORT))
    with requests.post(url, headers=headers, json=payload, timeout=(15, 200),
                       allow_redirects=False, stream=True) as response:
        rec['http'] = response.status_code
        if response.status_code != 200:
            raise Unavailable('API HTTP ' + str(response.status_code))
        for line in response.iter_lines():
            if not line.startswith(b'data: {'):
                continue
            event = json.loads(line[6:])
            if event.get('type') != 'response.completed':
                continue
            result = event['response']
            if result.get('model') != MODEL:
                raise Unavailable('unverified model')
            usage = result.get('usage') or {}
            rec.update(input=usage.get('input_tokens'), output=usage.get('output_tokens'),
                       cached=(usage.get('input_tokens_details') or {}).get('cached_tokens'),
                       usd=usage.get('cost_usd'), model=MODEL)
            return '\n'.join(p['text'] for o in result['output'] if o['type'] == 'message'
                             for p in o['content'] if p['type'] == 'output_text')
    raise Unavailable('missing completion')


class Budget:
    def __init__(self, folder, previous=()):
        self.folder = folder
        self.folder.mkdir(parents=True, exist_ok=True)
        self.events = list(previous)
        self.start = time.monotonic()
        self.prior = self.events[-1]['elapsed'] if self.events else 0
        self.phase = folder.name

    def log(self, kind, **fields):
        row = dict(kind=kind, phase=self.phase,
                   elapsed=round(time.monotonic()-self.start+self.prior, 3), **fields)
        self.events.append(row)
        with (self.folder/'trace.jsonl').open('a') as f:
            print(json.dumps(row, ensure_ascii=False), file=f)

    def left(self):
        if time.monotonic()-self.start+self.prior >= DEADLINE:
            return 0
        return LIMIT - sum(e['kind'] in ('tool', 'request') for e in self.events)

    def ask(self, instructions, messages):
        for i in range(3):
            if self.left() <= 0:
                return ''
            rec = {}
            try:
                answer = complete(instructions, messages, rec)
                self.log('request', **rec, answer=answer)
                return answer.strip()
            except (requests.RequestException, Unavailable, ValueError) as exc:
                self.log('request', **rec, error=type(exc).__name__)
                if i == 2 or rec.get('http') in (401, 403, 400):
                    raise Unavailable('API failed, inspect HTTP status') from None
                time.sleep(3 * (i+1))

    def finish(self, **info):
        self.log('end')
        dump(self.folder/'done.json', dict(**info, events=self.events, version=VERSION))
