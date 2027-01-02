"""Check exported tables against each other, without running any tests or models."""
import csv
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent

def rows(name):
    with (ROOT / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        data = list(csv.DictReader(f))
    assert data and all(None not in row and None not in row.values() for row in data)
    return data

def main():
    cases = rows('cases_51')
    keys = {r['槽位'] for r in cases}
    assert len(keys) == len(cases) == 51
    assert len({k[1:] for k in keys}) == 37
    assert Counter(k[0] for k in keys) == {'G':24, 'M':27}
    for name, label, n in [('confirmed_31','严格恢复',31), ('unconfirmed_13','仅官方恢复',13),
                           ('unresolved_7','未恢复',7)]:
        subset = rows(name)
        assert len(subset) == n and subset == [r for r in cases if r['等级'] == label]
    assert Counter(r['因果证据'] for r in rows('confirmed_31')) == {'单因素':9,'四格联合':4,'整组翻转':18}
    trials = rows('intervention_details')
    by = {r['证据号']:r for r in trials}
    assert len(by) == len(trials) == 451
    assert len({(r['槽位'],r['测试指纹']) for r in trials}) == 308
    for r in trials:
        assert r['证据号'] == '-'.join(r[k] for k in ('槽位','批次','实验臂'))
        assert len(r['评分FDA']) == 3 and set(r['评分FDA']) <= {'0','1'}
    gaps = {r['槽位']:r for r in rows('information_gap')}
    assert set(gaps) == keys
    hits = {b:{k for k in keys if by[k+'-'+b+'-edit']['评分FDA']=='110'} for b in ['first','deep']}
    assert (len(hits['first']),len(hits['deep']),hits['first'] & hits['deep']) == (2,39,{'M075'})
    for r in cases:
        k = r['槽位']
        anchor, zero = r['原执行'].split()
        primary, code = r['主编辑执行'].split()
        assert by[anchor]['评分FDA'] == zero == '000'
        assert by[primary]['评分FDA'] == code == gaps[k]['主编辑结果']
        assert gaps[k]['首轮结果'] == by[k+'-first-edit']['评分FDA']
        assert code[0] == r['官方恢复']
        if r['语义恢复']=='1':
            assert code=='110' and r['隔离判决']=='PR'
        if code=='110':
            pos, yes, arrow, neg, no = r['独立复验及撤销'].split()
            assert arrow == '→' and by[pos]['评分FDA'] == yes == '110'
            assert by[neg]['评分FDA'] == no == '000'
            assert by[primary]['测试指纹'] == by[pos]['测试指纹'] == by[neg]['撤销对象']
            assert by[anchor]['测试指纹'] == by[neg]['测试指纹']
    repo = rows('repository_summary')
    assert len(repo) == 12
    for g in repo:
        block = [r for r in cases if r['仓库']==g['仓库']]
        assert len(block)==int(g['槽位'])
        assert len({x['槽位'][1:] for x in block}) == int(g['独立需求'])
        assert sum(int(r['语义恢复']) for r in block)==int(g['严格'])==len(block)-int(g['未决'])
    reg = rows('revision_regressions')
    assert len(reg)==121 and len({r['版本对'] for r in reg})==77
    assert all(r['Faith']=='10' for r in reg)
    assert Counter(r['口径'] for r in reg)=={'初终稿':18,'候选':28,'保留':22,'快照':44,'v2':9}
    assert Counter(r['方法'] for r in reg if r['口径']=='v2') == {'v2B':2,'v2C':7}
    for r in reg:
        if r['口径']=='v2':
            assert by[r['原评分证据'].split()[-1]]['测试指纹']==r['后稿']
    print('PASS: 51 cases, 451 scored rows, 121 regression records, 77 distinct version pairs')

if __name__ == '__main__':
    main()
