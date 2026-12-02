r"""E3c：两个独立需要 + 冲突仲裁（副本，2026-12-02）。

不把两个需要塞进一个 reward：
- 存在需要：energy 离 floor 够不够；
- 成长需要：GrowthNeed.pressure（安全无新区域时上升，新区域满足，不安全退）。

仲裁：
- 不安全/余量不足 -> HOLD；
- 安全且成长压力 > 阈值 -> LEAVE；
- 否则 HOLD。

8 个状态里取 held-out 状态评估：floor 是否守住、区域/边是否增长。
不接 LLM/prompt；不改真机。

Run: .\.venv\Scripts\python.exe tools/two_need_holdout.py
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
from src.L5_cognition.growth import GrowthNeed  # noqa: E402
from src.L5_cognition.sandbox import clone_fast  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

STATES = 8
EVAL_FROM = 6
STEPS = 1000
SEEDS = (21, 22, 23)
GROWTH_THRESHOLD = 0.25
CP = Path("data/state/_two_need.pkl")


def floor() -> float:
    try:
        return float(json.loads(Path("data/state/metabolism.json").read_text(
            encoding="utf-8")).get("floor", 0.25))
    except (OSError, ValueError, TypeError):
        return 0.25


def make_state(base: Stream, i: int) -> Stream:
    c = clone_fast(base)
    c.rehearse_every = 0
    c.rng = np.random.default_rng(6000 + i)
    for j in range(i * 50):
        c.actions.choose = lambda *a, **k: LEAVE if j % 3 else HOLD
        c.landscape.set_noise_amplitude(0.02 * c.exploration_gain)
        c.step()
    return c


def run(state: Stream, mode: str, pressure0: float,
        floor_v: float, seed: int) -> dict:
    c = clone_fast(state)
    c.rehearse_every = 0
    c.rng = np.random.default_rng(seed)
    g = GrowthNeed(level=pressure0)
    seen = set()
    min_e = 1.0
    leaves = 0
    for _ in range(STEPS):
        safe = float(getattr(c, "energy", 0.0)) > floor_v + 0.05
        if mode == "hold":
            a = HOLD
        elif mode == "leave":
            a = LEAVE
        else:
            a = LEAVE if (safe and g.pressure > GROWTH_THRESHOLD) else HOLD
        leaves += int(a == LEAVE)
        c.actions.choose = lambda *args, **k: a
        c.landscape.set_noise_amplitude(0.02 * c.exploration_gain)
        before = set(seen)
        c.step()
        uid = c.detector.current_attractor
        new = uid is not None and int(uid) not in before
        if uid is not None:
            seen.add(int(uid))
        min_e = min(min_e, float(getattr(c, "energy", 0.0)))
        g.update(float(getattr(c, "energy", 0.0)), floor_v, new)
    return {"mode": mode, "min_energy": round(min_e, 4),
            "regions": len(seen), "edges": len(c.graph),
            "leave_share": round(leaves / STEPS, 4),
            "pressure": round(g.pressure, 4)}


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    base = Stream(read_config=True)
    assert persist.load_l5(base, name=CP.name)
    floor_v = floor()
    states = [make_state(base, i) for i in range(STATES)]
    pressures = [0.1 + 0.1 * i for i in range(STATES)]
    CP.unlink(missing_ok=True)

    checks = []
    for i in range(EVAL_FROM, STATES):
        hold = run(states[i], "hold", pressures[i], floor_v, 700 + i)
        arb = run(states[i], "arb", pressures[i], floor_v, 700 + i)
        checks.append({
            "state": i, "initial_pressure": pressures[i],
            "hold": hold, "arbitration": arb,
            "keeps_floor": arb["min_energy"] >= floor_v,
            "grows": (arb["regions"] > hold["regions"]
                      or arb["edges"] > hold["edges"]),
        })
    result = {"floor": floor_v, "threshold": GROWTH_THRESHOLD,
              "checks": checks,
              "all_keep_floor": all(c["keeps_floor"] for c in checks),
              "all_grow": all(c["grows"] for c in checks),
              "note": "副本需要仲裁；不是单标量 reward，也不是最终智慧。"}
    dest = Path("data/exp/two_need_holdout.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 两需要仲裁 held-out ==")
    for c in checks:
        a, h = c["arbitration"], c["hold"]
        print(f"  state={c['state']} keep={c['keeps_floor']} grow={c['grows']} "
              f"min_e={a['min_energy']} regions={a['regions']}/{h['regions']} "
              f"leave={a['leave_share']} pressure={a['pressure']}")
    print("all_keep_floor", result["all_keep_floor"],
          "all_grow", result["all_grow"])
    print(f"明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
