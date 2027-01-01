import sys,json,hashlib,shutil,os
from pathlib import Path
src,dest=map(Path,sys.argv[1:])
os.umask(0o077)
assert not dest.exists()
data=json.loads((src/'bundle.json').read_bytes())
print('copy',src,dest,flush=True)
for name,sha in data.items():
    assert '..' not in Path(name).parts and not Path(name).is_absolute() and 'results' not in Path(name).parts
    (dest/name).parent.mkdir(exist_ok=True,parents=True)
    shutil.copy2(src/name,dest/name)
    assert hashlib.sha256((dest/name).read_bytes()).hexdigest()==sha
shutil.copy2(src/'bundle.json',dest/'bundle.json')
