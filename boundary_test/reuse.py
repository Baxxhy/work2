"""Copy only unaltered generation stages. Does not read any scoring directory."""
import json
import shutil
from pathlib import Path

from policy import collision, setup_failure

HERE = Path(__file__).resolve().parent


def reuse(split, parent, tag):
    assert parent!=tag and parent.isalnum() and tag.isalnum()
    ids = [line.split()[0].zfill(3) for line in (HERE/'split.tsv').read_text().splitlines()
           if line.split()[-1]==split]
    for g in 'GM':
        for num in ids:
            source = HERE/'runs'/parent/g/'audit'/num
            dest = HERE/'runs'/tag/g/'audit'/num
            def load(name):
                return json.loads((source/name/'done.json').read_text())
            assert all(load(k)['version']=='bt2' for k in 'ABCD')
            a, initial, panel = [load(k) for k in ('A','initial','boundary')]
            keep = ['A','initial','boundary']
            if not collision(panel['rows']):
                keep.extend(['B','D'])
            if setup_failure(initial['rows'],a['logs']):
                if 'D' in keep and a['code']==load('D')['code']:
                    # Recompute only if the newly reachable fallback was previously skipped.
                    keep.remove('D')
            else:
                keep.append('C')
            dest.mkdir(parents=True,exist_ok=True)
            print(g,num,sorted(set('ABCD')-set(keep)))
            for name in keep:
                if not (dest/name).exists():
                    shutil.copytree(source/name,dest/name)
            for f in source.glob('meta-*.json'):
                shutil.copyfile(f,dest/('prior-'+f.name))
            (dest/'reuse.json').write_text(json.dumps(dict(parent=parent,stages=keep)))


if __name__=='__main__':
    reuse('dev','main','fix')
