r"""理解/判断可证伪测试（副本，2026-11-30）。

不接 LLM/prompt，不改真机。三项：
1. 语义等价：同义异形词（“在吗”/“你在吗”）的表示，是否比无关词更接近；
2. 未见泛化：自我模型在 A→B、C→D 上学习后，能否对没见过的 E 给出合理预测；
3. 后果敏感判断：ActionGate 的输入里有没有“后果/结果”可言，还是只有当前张力。

测试允许失败；失败要写清楚缺什么。

Run: .\.venv\Scripts\python.exe tools\wisdom_probe.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L3_memory.heard import vectorize  # noqa: E402
from src.L5_cognition.action import ActionGate  # noqa: E402
from src.L5_cognition.self_model import OnlineSelfModel  # noqa: E402


def cosine(a, b) -> float:
    num = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return num / (na * nb) if na and nb else 0.0


def probe_semantic_equivalence() -> dict:
    same_pairs = [
        ("在吗", "你在吗"),
        ("我回来了", "我到家了"),
        ("你好", "您好"),
        ("谢谢", "多谢"),
        ("再见", "拜拜"),
        ("吃饭了吗", "吃过饭了吗"),
    ]
    diff_pairs = [
        ("在吗", "今天下雨"),
        ("我回来了", "明天开会"),
        ("你好", "机器人"),
        ("谢谢", "柠檬"),
        ("再见", "红色"),
        ("吃饭了吗", "算法"),
    ]
    same = [cosine(vectorize(a), vectorize(b)) for a, b in same_pairs]
    diff = [cosine(vectorize(a), vectorize(b)) for a, b in diff_pairs]
    same_mean = sum(same) / len(same)
    diff_mean = sum(diff) / len(diff)
    observed = same_mean - diff_mean

    # 置换检验：标签随机重排，看看这个差值是不是碰巧。
    import random
    rng = random.Random(0)
    vals = same + diff
    hits = 0
    trials = 2000
    for _ in range(trials):
        rng.shuffle(vals)
        s = sum(vals[:len(same)]) / len(same)
        d = sum(vals[len(same):]) / len(diff)
        if (s - d) >= observed:
            hits += 1
    p = hits / trials
    separated = bool(observed > 0 and p < 0.05)
    return {
        "same_pairs": [{"a": a, "b": b, "cosine": round(c, 4)}
                        for (a, b), c in zip(same_pairs, same)],
        "diff_pairs": [{"a": a, "b": b, "cosine": round(c, 4)}
                        for (a, b), c in zip(diff_pairs, diff)],
        "same_mean": round(same_mean, 4),
        "diff_mean": round(diff_mean, 4),
        "perm_p": round(p, 4),
        "separated": separated,
        "verdict": "established" if separated else "not_established",
    }


def probe_generalization() -> dict:
    sm = OnlineSelfModel()
    for a, b in [(1, 2), (3, 4)]:
        sm.observe(a, b)
    pred_e = sm.predict(5)
    pred_ab = sm.predict(1)
    # 这不是“迁移”测试：它只是查表；没见过的 E 返回 None。
    return {"pred_1": pred_ab, "pred_5": pred_e,
            "can_predict_seen": pred_ab == 2,
            "can_generalize_unseen": pred_e is not None,
            "verdict": "not_established"}


def probe_consequence_judgment() -> dict:
    gate = ActionGate()
    import inspect
    params = list(inspect.signature(gate.choose).parameters)
    return {"choose_params": params,
            "has_outcome_or_reward": any(
                k in params for k in ("outcome", "reward", "consequence", "value")),
            "verdict": "not_established"}


def main() -> int:
    result = {
        "semantic_equivalence": probe_semantic_equivalence(),
        "generalization": probe_generalization(),
        "consequence_judgment": probe_consequence_judgment(),
        "note": "失败是结果，不是错误；不接 LLM/prompt。",
    }
    dest = Path("data/exp/wisdom_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 理解/判断可证伪测试 ==")
    for k, v in result.items():
        if k != "note":
            print(f"  {k}: {v}")
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
