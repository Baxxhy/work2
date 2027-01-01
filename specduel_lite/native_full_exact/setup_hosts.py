"""Stage the location-only ablation on three hosts and perform the original checks."""
import sys,concurrent.futures,subprocess,shlex,os
from pathlib import Path
from provision import build
here=Path(__file__).resolve().parent
os.umask(0o077)
raw=(here/'locations.json').read_bytes()
def setup(h):
    assert h in ['local','4x3090','qmx']
    sub='Baxxhy/work2/benchmarks/SpecGuardBench/.venv/bin/python'
    if h=='local':
        build(here.parent/'native_luna_1230/worker',here/'worker',h,raw)
        cmd=[str(Path.home()/sub),'-Bu','node.py','check']
        kw=dict(cwd=here/'worker')
    else:
        args=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=18','-o','ServerAliveInterval=15']
        src='~/Baxxhy/work2/specguard-native-luna-1230'
        dest='~/Baxxhy/work2/specguard-full-exact-1231'
        script=shlex.quote((here/'provision.py').read_text())
        subprocess.run(args+['-o','ClearAllForwardings=yes',h,f'python3 -B -c {script} {src} {dest} {h}'],input=raw,timeout=200,check=True)
        if h=='4x3090':args+=['-R','127.0.0.1:18088:127.0.0.1:7890']
        else:args+=['-o','ClearAllForwardings=yes']
        cmd=args+[h,f'cd {dest} && ~/{sub} -Bu node.py check']
        kw={}
    with (here/(h+'.check')).open('w') as out:
        subprocess.run(cmd,stdout=out,stderr=subprocess.STDOUT,check=True,timeout=250,**kw)
    print('CHECKED',h,flush=True)
with concurrent.futures.ThreadPoolExecutor(3) as pool:
    list(pool.map(setup,sys.argv[1:] or ['local','4x3090','qmx']))
