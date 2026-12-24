"""Use Lite identifiers only, before any outcomes are loaded."""
import random
from pathlib import Path

SEED = 20261224
HERE = Path(__file__).resolve().parent


def select(path):
    rows = [s for s in path.read_text().splitlines() if s and not s.startswith('#')]
    assert len(set(rows)) == len(rows) == 100
    rng = random.Random(SEED)
    pools = {}
    for i, row in enumerate(rows, 1):
        repo = row.split('.')[0]
        pools.setdefault(repo, []).append(i)
    order = []
    while any(pools.values()):
        for repo in rng.sample(sorted(pools), len(pools)):
            if pools[repo]:
                order.append(pools[repo].pop(rng.randrange(len(pools[repo]))))
    return ''.join(f'{i}\t{rows[i-1]}\t{("pilot" if pos < 6 else "dev" if pos < 26 else "rest")}\n'
                   for pos, i in enumerate(order))


if __name__ == '__main__':
    out = select(HERE.parent / 'dataset/SpecGuardBench/data/lite_set.tsv')
    (HERE / 'split.tsv').write_text(out)
