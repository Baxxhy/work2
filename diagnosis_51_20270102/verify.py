"""Recompute paired revision counts from anonymous transitions, stdlib only."""
import csv
from pathlib import Path
from collections import Counter

root = Path(__file__).resolve().parent
def rows(name):
    with (root / name).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))

transitions = rows("paired.csv")
expected = rows("risks.csv")
for method in ("v2B", "v2C"):
    data = [r for r in transitions if r["method"] == method]
    assert len(data) == 60
    stats = next(r for r in expected if r["method"] == method and r["scope"] == "all")
    for metric in ("faith", "detect", "fa"):
        counts = Counter(r[metric] for r in data)
        for pair in ("00","01","10","11"):
            assert counts[pair] == int(stats[metric + pair])
        print(method, metric, dict(counts))
    overlap = Counter((r["faith"]=="10", r["fa"]=="01", r["detect"]=="10") for r in data)
    for bits, n in overlap.items():
        assert int(stats["loss_fa_miss_" + "".join(str(int(i)) for i in bits)]) == n
    assert sum(r["fa"]=="01" and r["faith"]=="00" for r in data)==int(stats["FA_already_failing"])
