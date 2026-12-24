"""对已保存的预测做离线交叉。计算选位后才查历史事件表。"""
import ast
import csv
import json
import sys
from collections import defaultdict
from functools import reduce
from itertools import product
from operator import or_
from pathlib import Path

archive = (Path(__file__).resolve().parents[2] / "work2" / "diagnostics" /
           "20261207-082407-固定输入观察选择与源码对照")
if len(sys.argv) > 1:
    archive = Path(sys.argv[1])


def different(x, y):
    return "unknown" not in (x, y) and (type(x) is not type(y) or x != y)


def result(task, indexes, selected):
    terminal = reduce(or_, (task["terminal"][i] for i in indexes), 0)
    return terminal | task["full"][indexes[selected]] == (1 << task["targets"]) - 1


def choose(a, b):
    return next((i for i, (x, y) in enumerate(zip(a, b)) if different(x[0], y[1])), 0)


with (archive / "逐请求评分-12-07.csv").open(encoding="utf-8-sig", newline="") as stream:
    data = list(csv.DictReader(stream))
records = json.loads((archive / "原生评分证据-12-07.json").read_text())
evidence = records["evidence"]
groups = defaultdict(dict)
for row in data:
    assert row["status"] == "valid"
    groups[row["id"].split("-")[0]][row["info"], row["mode"]] = row
assert len(groups) == 24 and len(data) == 96
print("24 套固定输入方案，共用三项任务。每套四个候选，最多追加一处事件观测。")
names = {"contract": "仅需求", "source": "加源码"}
for name in names:
    predictions = [g[name, "predictions"] for g in groups.values()]
    correct = [row for row in predictions if row["required_correct"] == "4"]
    print(names[name], "直接选位成功", sum(g[name, "direct"]["all_targets"] == "True" for g in groups.values()),
          "先预测再选位成功", sum(row["all_targets"] == "True" for row in predictions))
    print("  需求期望、实现预测、差异预测答对的输入项数（各 96 项，存在复用）",
          *(sum(int(row[k+"_correct"]) for row in predictions)
            for k in ("required", "implementation", "divergence")))
    print("  需求期望四个都正确的方案", len(correct),
          "其中未完整检出的方案", sum(row["all_targets"] == "False" for row in correct))
print("\n沿用历史选择器，首个预计不一致的位置优先，无差异选首项。")
print("需求期望取自 / 实现预测取自 / 选位成功 / 同时该处期望正确 / 同时两列都正确 / 相对加源码组选位新增与损失")
hits = defaultdict(set)
qualified, exact = defaultdict(set), defaultdict(set)
examples = []
for key, group in groups.items():
    assert len({(r['task'], r['model'], r['selected_inputs']) for r in group.values()}) == 1
    for a, b in product(names, repeat=2):
        left, right = group[a, "predictions"], group[b, "predictions"]
        chosen = choose(ast.literal_eval(left["event_predictions"]),
                        ast.literal_eval(right["event_predictions"]))
        success = result(evidence[left["task"]], json.loads(left["selected_inputs"]), chosen)
        if a == b:
            assert "C" + str(chosen+1) == left["extra_local"]
            assert success == (left["all_targets"] == "True")
        if success:
            hits[a, b].add(key)
            i = json.loads(left["selected_inputs"])[chosen]
            truth = records["event_truth"][left["task"]][str(i)]
            predicted = [ast.literal_eval(row["event_predictions"])[chosen][pos]
                         for pos, row in enumerate((left, right))]
            if type(predicted[0]) is type(truth[0]) and predicted[0] == truth[0]:
                qualified[a, b].add(key)
                if type(predicted[1]) is type(truth[1]) and predicted[1] == truth[1]:
                    exact[a, b].add(key)
            if key in ("p09", "p14") and a != b:
                examples.append((key, names[a], names[b], "C"+str(chosen+1), predicted, truth))
baseline = hits["source", "source"]
for a, b in product(names, repeat=2):
    passed = hits[a, b]
    print(names[a], names[b], len(passed), len(qualified[a,b]), len(exact[a,b]),
          "新增", sorted(passed-baseline), "损失", sorted(baseline-passed))
print("交叉示例。每组数为[需求期望, 实现行为]，先列模型组合，后列历史记录")
for example in examples:
    print(*example)
print("同一响应中的两列系联合生成。无源码时第二列按指令假设一种错误实现。")
print("交叉仅为事后组合，不代表独立提示或端到端生成效果。历史真值只用于选位后的评分。")
print("\n回看 attrs 的完整预初始化事件表（只作离线分析，超出原来的单观测预算）。")
print("输入序号 slots keyword_only 显式传值 原文手工推得 历史需求值 历史实现值 仅终态可分")
for i, scenario in enumerate(evidence["pre_init"]["inputs"]):
    given = scenario["caller_value"]
    required = 11 if given else 7
    truth = records["event_truth"]["pre_init"][str(i)]
    assert required == truth[0]
    print(i, scenario["slots"], scenario["keyword_only"], given, required, *truth,
          bool(evidence["pre_init"]["terminal"][i]))
