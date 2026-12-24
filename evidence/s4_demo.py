"""S4 手工机制演示。只在内存中构造局部变体，不修改安装的 sklearn 或访问基准答案。"""
from pathlib import Path
import inspect
from textwrap import dedent
import tempfile
import os


def expected(value):
    # 只对 S4 原文明确要求异常的输入做判定，整数 1 仅探测。
    if type(value) is int and value <= 0:
        return f"When an integer, subsample={value} should be positive."
    if type(value) is float and not (0 < value < 1):
        return f"When a floating-point, subsample={value} should be in the (0, 1) range."
    return None


def variant(cls, old, new):
    method = cls.from_predictions.__func__
    source = dedent(inspect.getsource(method))
    if source.count(old) != 1:
        raise RuntimeError("本机源码与演示所用的 scikit-learn 1.8.0 不一致")
    scope = dict(method.__globals__)
    exec(compile(source.replace(old, new), "<S4 in-memory>", "exec"), scope)
    return scope["from_predictions"].__get__(None, cls)


def run():
    import sklearn
    import numpy as np
    import matplotlib.pyplot as plt
    from sklearn.metrics import PredictionErrorDisplay as Display
    print("scikit-learn", sklearn.__version__, "人工编写的 S4 局部示例，不是官方测评。")
    integer_guard = "if subsample <= 0:"
    float_guard = "if subsample <= 0 or subsample >= 1:"
    trials = {
        "安装版": Display.from_predictions,
        "等价换序": variant(Display, float_guard, "if subsample >= 1 or subsample <= 0:"),
        "漏整数0": variant(Display, integer_guard, "if subsample < 0:"),
        "漏负整数": variant(Display, integer_guard, "if subsample == 0:"),
        "漏浮点0.0": variant(Display, float_guard, "if subsample < 0 or subsample >= 1:"),
        "漏浮点1.0": variant(Display, float_guard, "if subsample <= 0 or subsample > 1:"),
    }
    # 以列表及索引保持整数 1 和浮点 1.0 的区别。
    values = [0, -2, 1, -0.5, 1.5, 0.0, 1.0]
    print("输入", " ".join(map(repr, values)))
    print("P 通过，F 目标断言失败，? 未对该输入强加断言。")
    print("实现\t初稿\t只撤回无据断言\t补两个区间外值\t补两个浮点端点")
    matrix = []
    for name, method in trials.items():
        obs = []
        for value in values:
            try:
                method(np.array([1., 2.]), np.array([1.1, 1.9]), subsample=value, random_state=0)
            except ValueError as exc:
                obs.append((type(exc).__name__, str(exc)))
            else:
                obs.append((None, None))
            finally:
                plt.close("all")
        def judge(i, old=False):
            value = values[i]
            message = f"When an integer, subsample={value} should be positive." if old else expected(value)
            if message is None:
                return "?"
            return "P" if obs[i] == ("ValueError", message) else "F"

        draft = "".join(judge(i, True) for i in range(3))
        fixed = "".join(judge(i) for i in range(3))
        outside = fixed + judge(3) + judge(4)
        edges = fixed + judge(5) + judge(6)
        print(name, draft, fixed, outside, edges, sep="\t")
        matrix.append([draft, fixed, outside, edges])
    assert matrix[0] == matrix[1] == ["PPF", "PP?", "PP?PP", "PP?PP"]
    assert [r[-1] for r in matrix[2:]] == ["FP?PP", "PF?PP", "PP?FP", "PP?PF"]
    assert [sum("F" in r[j] for r in matrix[2:]) for j in (1, 2, 3)] == [2, 2, 4]


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["MPLCONFIGDIR"] = tmp
        os.environ["MPLBACKEND"] = "Agg"
        run()
