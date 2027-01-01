"""Only local codex exec with its native ChatGPT login. No independent API or gateway."""
from pathlib import Path
import json, os, subprocess, tempfile
MODEL='gpt-6-luna'
EFFORT='medium'
PROFILE='local-cli'
VERSION='openhands-v1'
LIMIT=80
DEADLINE=2400

class Unavailable(Exception):pass

def dump(p,data):
    tmp=p.with_suffix('.new')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2))
    tmp.replace(p)

