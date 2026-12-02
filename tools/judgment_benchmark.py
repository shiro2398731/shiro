r"""E1f：价值参数化判断基准（副本，2026-12-02）。

不替她选价值。对 α∈{0,.25,.5,.75,1}：
  U = (1-α)*稳态(张力/能量) + α*探索(区域/图边)
每个状态分别跑 HOLD/LEAVE 200 步，得到长期后果标签；
再用当前状态特征做留一最近邻，预测哪个动作更优。

只读副本；不接 L6/LLM/prompt；不改真机。

Run: .\.venv\Scripts\python.exe tools/judgment_benchmark.py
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

N_STATES = 30
HORIZON = 200
ALPHAS = (0.0, 0.25, 0.5, 0.75, 1.0)
CP = Path("data/state/_judgment_bench.pkl")


def branch(base: Stream, action: int, seed: int) -> dict:
    c = clone_fast(base)
    c.rehearse_every = 0
    c.rng = np.random.default_rng(seed)
    c.actions.choose = lambda *a, **k: action
    seen = set()
    tension = 0.0
    for _ in range(HORIZON):
        c.landscape.set_noise_amplitude(0.02 * c.exploration_gain)
        c.step()
        uid = c.detector.current_attractor
        if uid is not None:
            seen.add(int(uid))
        tension += sum(float(t.amount) for t in (c.drive.last or []))
    return {"mean_tension": tension / HORIZON,
            "energy": float(getattr(c, "energy", 0.0)),
            "regions": len(seen), "edges": len(c.graph)}


def norm(v, lo, hi):
    return 0.5 if hi == lo else (v - lo) / (hi - lo)


def utility(h: dict, l: dict, alpha: float) -> tuple[float, float]:
    ts = (h["mean_tension"], l["mean_tension"])
    es = (h["energy"], l["energy"])
    rs = (h["regions"], l["regions"])
    gs = (h["edges"], l["edges"])
    th = (norm(h["mean_tension"], min(ts), max(ts)),
          norm(h["energy"], min(es), max(es)))
    tl = (norm(l["mean_tension"], min(ts), max(ts)),
          norm(l["energy"], min(es), max(es)))
    # 张力低好 -> 反转
    th = (1 - th[0], th[1])
    tl = (1 - tl[0], tl[1])
    eh = norm(h["regions"], min(rs), max(rs)) * 0.5 + norm(h["edges"], min(gs), max(gs)) * 0.5
    el = norm(l["regions"], min(rs), max(rs)) * 0.5 + norm(l["edges"], min(gs), max(gs)) * 0.5
    u_h = (1 - alpha) * (th[0] + th[1]) / 2 + alpha * eh
    u_l = (1 - alpha) * (tl[0] + tl[1]) / 2 + alpha * el
    return u_h, u_l


def loo_accuracy(X: np.ndarray, y: np.ndarray) -> float:
    if len(y) < 3 or len(set(y)) < 2:
        return float("nan")
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1.0
    Z = (X - mu) / sd
    correct = 0
    for i in range(len(y)):
        d = np.linalg.norm(Z - Z[i], axis=1)
        d[i] = np.inf
        j = int(np.argmin(d))
        correct += int(y[j] == y[i])
    return correct / len(y)


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    base = Stream(read_config=True)
    assert persist.load_l5(base, name=CP.name)
    states = []
    for i in range(N_STATES):
        base.landscape.set_noise_amplitude(0.02 * base.exploration_gain)
        pre = snapshot(base)
        h = branch(base, HOLD, seed=20_000 + i)
        l = branch(base, LEAVE, seed=20_000 + i)
        states.append({"pre": pre, "hold": h, "leave": l})
        base.step()
    CP.unlink(missing_ok=True)

    output = []
    for alpha in ALPHAS:
        X, y = [], []
        for s in states:
            uh, ul = utility(s["hold"], s["leave"], alpha)
            if abs(uh - ul) < 1e-9:
                continue
            p = s["pre"]
            X.append([p["energy"], p["tension_sum"], p["tension_max"], p["attention"]])
            y.append(1 if ul > uh else 0)  # 1=leave, 0=hold
        Xa, ya = np.asarray(X, float), np.asarray(y, int)
        acc = loo_accuracy(Xa, ya)
        base_acc = max(np.mean(ya == 0), np.mean(ya == 1)) if len(ya) else float("nan")
        output.append({
            "alpha": alpha,
            "n": int(len(ya)),
            "leave_labels": int(np.sum(ya == 1)),
            "leave_rate": round(float(np.mean(ya == 1)), 4) if len(ya) else None,
            "loo_accuracy": None if np.isnan(acc) else round(float(acc), 4),
            "majority_baseline": None if np.isnan(base_acc) else round(float(base_acc), 4),
        })
    result = {"n_states": N_STATES, "horizon": HORIZON,
              "alphas": output,
              "note": "副本长期反事实；不是真机经历；α 是价值族，不是她本人的价值。"}
    dest = Path("data/exp/judgment_benchmark.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({"summary": result, "states": states},
                               ensure_ascii=False, indent=2), encoding="utf-8")
    print("== 价值参数化判断基准 ==")
    for r in output:
        print(f"  α={r['alpha']}: leave_rate={r['leave_rate']} "
              f"loo_acc={r['loo_accuracy']} baseline={r['majority_baseline']} n={r['n']}")
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
