"""合成算例，使用规定的四条候选规则，不依赖模型或真实工程。"""
from itertools import combinations, product

rules = {
    "券后≥100": lambda g, d: 0 if g-d >= 100 else 10,
    "券后>100": lambda g, d: 0 if g-d > 100 else 10,
    "券前≥100": lambda g, d: 0 if g >= 100 else 10,
    "券前>100": lambda g, d: 0 if g > 100 else 10,
}
r, c, t, alt = rules
points = ((120, 20), (120, 30), (100, 10), (120, 10), (90, 0))


def fee(name, case):
    return rules[name](*case)


def accepts(name, case, value):
    return fee(name, case) == value


def choose_probe(candidates, available):
    pairs = [(u, v) for u, v in combinations(candidates, 2) if (u == r) != (v == r)]
    return {p: sum(fee(u, p) != fee(v, p) for u, v in pairs) for p in available}


def matching(test, observations):
    # 回放两种运费，按断言的实际接受行为筛选相容的候选规则。
    return [k for k in rules if all(accepts(test, p, y) == accepts(k, p, y)
                                    for p, y in product(observations, (0, 10)))]


print("合成演示，仅说明机制。需求 R、源码 C、原断言 T、备选读法依次为", *rules)
print("场景(券前,券额)  R  C  T  备选  原测试  改后测试")
for point in points:
    output = fee(c, point)
    print(point, *(fee(rule, point) for rule in rules),
          *("通过" if accepts(name, point, output) else "失败" for name in (t, r)))
remaining = matching(t, points[:1])
scores = choose_probe(remaining, points[1:])
probe = max(scores, key=scores.get)
print("首次失败后与 T 一致的规则", remaining)
print("各补测点分开的保留/修改假设对", scores)
print("优先补测", probe, "之后与 T 一致的规则", matching(t, [points[0], probe]))
assert probe == (120, 30) and scores[probe] == 2
assert matching(t, [points[0], probe]) == [t, alt]
assert matching(t, points[:3]) == [t]
assert not accepts(t, probe, fee(r, probe))
assert fee(c, points[0]) != fee(r, points[0]) and fee(c, probe) == fee(r, probe)
assert [accepts(r, p, fee(c, p)) for p in points[:2]] == [False, True]
# 以下四种策略均为手写函数，未调用模型。
policies = {
    "依需求": lambda req, code: req,
    "抄源码": lambda req, code: code,
    "永远≥": lambda req, code: r,
    "反向读需求": lambda req, code: c if req == r else r,
}
print("\n同一笔券后 100、回放运费 0。列为 (原需求,≥实现)、(原需求,>实现)、(对照需求,≥实现)、(对照需求,>实现)")
for desc, policy in policies.items():
    decisions = [accepts(policy(req, code), points[0], 0)
                 for req, code in product((r, c), repeat=2)]
    stable = decisions[0] == decisions[1] and decisions[2] == decisions[3]
    responsive = decisions[0] != decisions[2] and decisions[1] != decisions[3]
    correct = decisions == [True, True, False, False]
    print(desc, "".join("收" if yes else "拒" for yes in decisions),
          "换源码稳定", stable, "改条款敏感", responsive, "方向正确", correct)
    assert correct == (desc == "依需求")
print("\n联合漏检示例，测试也照搬券后>100。五个原测试都通过，但第一处行为违约。")
assert all(accepts(c, p, fee(c, p)) for p in points)
assert not accepts(c, points[0], fee(r, points[0]))
