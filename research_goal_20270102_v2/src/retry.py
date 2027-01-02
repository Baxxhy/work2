from pathlib import Path
import json,shutil
src=Path('src/model.py').read_text()
assert not any(p for p in Path('private').glob('*.json') if 'kex_exchange' not in p.read_text() and 'Connection closed' not in p.read_text())
pending=[p.stem for p in Path('private').glob('*.json')]
print('connection-only retries',pending)
exec(src.split("save('results/prompt.json'")[0])
assert read('results/prompt.json')['prompt']==prompt
with tunnel(True),cf.ThreadPoolExecutor(3) as ex:
 prefix=dict(zip(HOSTS,ex.map(deploy,HOSTS)))
 queue(pending,dict(local=2,qmx=2,**{'4x3090':2}),{t:HOSTS for t in pending},work)
