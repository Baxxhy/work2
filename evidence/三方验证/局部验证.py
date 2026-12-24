"""Replay two audited frozen tests on local libraries, with controlled observations.
Run with python3 -B 局部验证.py. No benchmark labels, witnesses or patches are loaded.
This is a hand-designed mechanism check, not a generator or benchmark result.
"""
from pathlib import Path
import json, hashlib, os, tempfile
from functools import wraps
from importlib.metadata import version
from itertools import product

root = Path(__file__).resolve().parents[2]
tmp = tempfile.TemporaryDirectory()
os.environ["MPLCONFIGDIR"] = tmp.name
os.environ["MPLBACKEND"] = "Agg"
expected = {
    37: "3ea166b04b4a568d9d71d10a76562e7b03daf6d4afbb452596a1686b255034af",
    50: "edf51e5dc699b787be8535d5ec83a8e606d28f0113eda0b52e386d65237fb5e7",
}

def frozen(i):
    lite = (root/"dataset/SpecGuardBench/lite_set.tsv").read_text().splitlines()
    iid, sid = [s.split("\t") for s in lite if s and not s.startswith("#")][i-1]
    base = root/"repro/specguardbench/lite codex 6luna/错误源码/output/runs"
    file, = base.glob("*/baseline_output/local_codex_gpt-6-luna/"+iid+"_"+sid+".json")
    code = json.loads(file.read_text())["certificates"][sid]["code"]
    if hashlib.sha256(code.encode()).hexdigest() != expected[i]:
        raise ValueError("Only the reviewed local test can be loaded")
    return code

def run(code, make_case, intervene):
    ns = {}
    exec(compile(code,"<reviewed_test>","exec"),ns)
    target = ns["target"]
    calls = []
    @wraps(target)
    def proxy(*args,**kwargs):
        calls.append(True)
        value = target(*args,**kwargs)
        return intervene(value)
    ns["target"] = proxy
    try:
        ns["check_case"](make_case(ns))
    except AssertionError:
        verdict = "拒绝"
    else:
        verdict = "接受"
    if len(calls)!=1:
        raise AssertionError("Target was not executed exactly once")
    return verdict

def plot():
    code = frozen(37)
    # A missing label is not a precondition of the legend=False clause.
    guard = 'if bound.arguments.get("label") is None:'
    assert code.count(guard)==1
    revised = code.replace(guard,'if legend is False or bound.arguments.get("label") is None:')
    print("037  检查层配置字段。干预发生在真实调用之后，未验证最终画布。")
    print("label | 观测到的层 legend | 原检查 | 候选检查")
    for label,observed in product([None,'label-A','复查-B'], [False,True]):
        def case(ns):
            p=ns["Plot"]({"x":[0,1],"y":[1,2]})
            return {"args":(p,ns["Dots"]()),"kwargs":{"legend":False,"label":label}}
        def replace(plot):
            assert plot._layers[-1]["legend"] is False
            plot._layers[-1]["legend"]=observed
            return plot
        pair=[run(c,case,replace) for c in [code,revised]]
        assert pair[0]==('拒绝' if label is None and observed else '接受')
        assert pair[1]==('拒绝' if observed else '接受')
        print(label,observed,*pair,sep=' | ')

def merge():
    code=frozen(50)
    old="if expected_left != expected_right:"
    assert code.count(old)==1
    # Require removal of the original name only when neither side keeps it.
    revised=code.replace(old,"if expected_left != expected_right and name not in (expected_left, expected_right):")
    deleted=code.replace(old,"if False:")
    variants=(code,deleted,revised)
    print("050  检查重名非键列。两侧键名不同，值列唯一，候选只改一个条件。")
    print("后缀 | 行为 | 原检查 | 禁用末条断言 | 局部修订")
    for pair in [(None,'_R'),('_L',None),('_L','_R'),(None,'_hold'),('_hold',None)]:
        def case(ns):
            x = next(ns["build_cases"]())
            x['kwargs']['suffixes']=pair
            return x
        left,right=['value'+(s or '') for s in pair]
        for change in ['原返回','丢失左列','丢失右列']+(['多出原名列'] if all(pair) else []):
            def replace(df):
                assert list(df.columns)==['left_key',left,'right_key',right]
                if change=='丢失左列': return df.drop(columns=[left])
                if change=='丢失右列': return df.drop(columns=[right])
                if change=='多出原名列': return df.assign(value=0)
                return df
            v=[run(c,case,replace) for c in variants]
            if change=="多出原名列":assert v==["拒绝","接受","拒绝"]
            assert v[2]==('接受' if change=='原返回' else '拒绝')
            print(pair,change,*v,sep=' | ')
    def as_is(x):return x
    print("原生成器的 5 个输入，未替换输出，依次是原检查、禁用、局部修订")
    for i in range(5):
        print(i,*[run(c,lambda ns:list(ns["build_cases"]())[i],as_is) for c in variants])
    def no_error(ns):
        import pandas as pd
        ns['target'] = lambda *args,**kwargs: pd.DataFrame()
        return list(ns['build_cases']())[4]
    # For the invalid suffix pair synthesize an ordinary return in a separate harness.
    for c in variants:
        ns={}
        exec(compile(c,"<reviewed_test>","exec"),ns)
        x=no_error(ns)
        try:ns["check_case"](x)
        except AssertionError:pass
        else:raise AssertionError("Lost the obligation to reject two None suffixes")
    print("两侧均 None、重名且错误地正常返回时，三份测试都拒绝。")

if __name__=="__main__":
    if not __debug__: raise RuntimeError("Assertions must be enabled")
    print("seaborn",version("seaborn"),"pandas",version("pandas"))
    plot()
    merge()
