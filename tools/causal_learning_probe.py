r"""E1c：匹配状态的反事实配对 + 后果模型（副本，2026-12-02）。

同一个 pre-state，克隆两份：
- 一份强制 HOLD，一份强制 LEAVE，各走一步；
- 记录成对后果（张力/能量/是否转移）。
然后用一个极小的线性模型预测后果；在 held-out 状态上比较：
- 模型 MAE 是否优于“猜训练均值”；
- 按预测张力选动作，是否比随机更常选到低张力动作。

不接 L6/LLM/prompt；不改真机。

Run: .\.venv\Scripts\python.exe tools\causal_learning_probe.py
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.common import persist  # noqa: E402
from src.L5_cognition.action import HOLD, LEAVE  # noqa: E402
from src.L5_cognition.sandbox import clone_fast  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402
from src.L3_memory.experience import snapshot  # noqa: E402

N_STATES = 100
CP = Path("data/state/_causal_learn.pkl")


def clone_action(base: Stream, action: int, seed: int, amp: float) -> Stream:
    c = clone_fast(base)
    c.rehearse_every = 0
    c.rng = np.random.default_rng(seed)
    c.actions.choose = lambda *a, **k: action
    c.landscape.set_noise_amplitude(amp)
    return c


def rows_for(base: Stream) -> list[dict]:
    rows = []
    for i in range(N_STATES):
        base.landscape.set_noise_amplitude(0.02 * base.exploration_gain)
        pre = snapshot(base)
        amp = 0.02 * base.exploration_gain
        seed = 10_000 + i
        for action, name in ((HOLD, "hold"), (LEAVE, "leave")):
            c = clone_action(base, action, seed, amp)
            c.step()
            post = snapshot(c)
            rows.append({
                "pair": i, "action": name,
                "pre": pre, "post": post,
                "d_tension": round(post["tension_sum"] - pre["tension_sum"], 6),
                "d_energy": round(post["energy"] - pre["energy"], 6),
                "transition": pre["uid"] != post["uid"],
            })
        # 推进基础流，换一个状态
        base.step()
    return rows


def features(row: dict) -> list[float]:
    p = row["pre"]
    return [1.0, p["energy"], p["tension_sum"], p["tension_max"],
            p["attention"], 1.0 if row["action"] == "leave" else 0.0]


def fit_ridge(X: np.ndarray, y: np.ndarray, lam: float = 1.0) -> np.ndarray:
    n, d = X.shape
    A = X.T @ X + lam * np.eye(d)
    return np.linalg.solve(A, X.T @ y)


def evaluate(rows: list[dict]) -> dict:
    pairs = sorted({r["pair"] for r in rows})
    split = int(len(pairs) * 0.7)
    train_pairs = set(pairs[:split])
    test_pairs = set(pairs[split:])
    train = [r for r in rows if r["pair"] in train_pairs]
    test = [r for r in rows if r["pair"] in test_pairs]
    X = np.asarray([features(r) for r in train])
    y = np.asarray([r["d_tension"] for r in train])
    w = fit_ridge(X, y)
    base = float(np.mean(y))
    pred = np.asarray([features(r) for r in test]) @ w
    actual = np.asarray([r["d_tension"] for r in test])
    mae = float(np.mean(np.abs(pred - actual)))
    mae_base = float(np.mean(np.abs(base - actual)))

    # 判断测试：每个 held-out pair 选预测张力更低的动作，实际是否更低。
    by_pair = {}
    for r, p in zip(test, pred):
        by_pair.setdefault(r["pair"], []).append((r, float(p)))
    correct = 0
    compared = 0
    for pair, vals in by_pair.items():
        if len(vals) != 2:
            continue
        hold, leave = next(v for v in vals if v[0]["action"] == "hold"), next(v for v in vals if v[0]["action"] == "leave")
        chosen = hold if hold[1] <= leave[1] else leave
        other = leave if chosen is hold else hold
        compared += 1
        if chosen[0]["d_tension"] <= other[0]["d_tension"]:
            correct += 1
    return {
        "train_states": len(train_pairs), "test_states": len(test_pairs),
        "mae": round(mae, 6), "mae_baseline": round(mae_base, 6),
        "beats_baseline": bool(mae < mae_base),
        "choice_accuracy": round(correct / compared, 4) if compared else None,
        "choice_states": compared,
        "weights": [round(float(x), 5) for x in w],
    }


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    base = Stream(read_config=True)
    assert persist.load_l5(base, name=CP.name)
    rows = rows_for(base)
    CP.unlink(missing_ok=True)
    hold_rows = [r for r in rows if r["action"] == "hold"]
    leave_rows = [r for r in rows if r["action"] == "leave"]
    paired = []
    for h, l in zip(hold_rows, leave_rows):
        paired.append({
            "tension_gap": round(h["d_tension"] - l["d_tension"], 6),
            "energy_gap": round(h["d_energy"] - l["d_energy"], 6),
        })
    tension_gaps = [p["tension_gap"] for p in paired]
    result = {
        "states": N_STATES,
        "rows": len(rows),
        "hold_mean_d_tension": round(float(np.mean([r["d_tension"] for r in hold_rows])), 6),
        "leave_mean_d_tension": round(float(np.mean([r["d_tension"] for r in leave_rows])), 6),
        "hold_mean_d_energy": round(float(np.mean([r["d_energy"] for r in hold_rows])), 6),
        "leave_mean_d_energy": round(float(np.mean([r["d_energy"] for r in leave_rows])), 6),
        "leave_transitions": sum(1 for r in leave_rows if r["transition"]),
        "paired_tension_gap_mean": round(float(np.mean(tension_gaps)), 6),
        "paired_tension_gap_abs_mean": round(float(np.mean([abs(x) for x in tension_gaps])), 6),
        "hold_better_sign_consistency": round(
            sum(1 for x in tension_gaps if x < 0) / len(tension_gaps), 4),
        "evaluation": evaluate(rows),
        "note": "匹配状态的反事实一步后果；不是她真机经历。",
    }
    dest = Path("data/exp/causal_learning_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({"summary": result, "rows": rows},
                               ensure_ascii=False, indent=2), encoding="utf-8")
    print("== 匹配状态反事实 + 后果模型 ==")
    for k, v in result.items():
        print(f"  {k}: {v}")
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
