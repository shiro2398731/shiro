r"""E1h：自适应双需求（副本，2026-12-02）。

不用手设的 0.65：
- 安全地板来自她自己的 data/state/metabolism.json（floor）；
- 离开成本从副本一次短程 LEAVE 实测；
- 策略：energy - 2*leave_cost <= floor -> HOLD；否则 LEAVE。

目标仍是同时：最低能量 >= floor；区域/图边多于 HOLD-only。

只读副本；不改真机；不接 L6/LLM/prompt。

Run: .\.venv\Scripts\python.exe tools/adaptive_need_probe.py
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

STEPS = 1000
CP = Path("data/state/_adaptive_need.pkl")


def load_floor() -> float:
    p = Path("data/state/metabolism.json")
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return float(d.get("floor", 0.25))
    except (OSError, ValueError, TypeError):
        return 0.25


def estimate_leave_cost(base: Stream) -> float:
    c = clone_fast(base)
    c.rehearse_every = 0
    c.rng = np.random.default_rng(777)
    c.actions.choose = lambda *a, **k: LEAVE
    drops = []
    prev = float(c.energy)
    for _ in range(20):
        c.landscape.set_noise_amplitude(0.02 * c.exploration_gain)
        c.step()
        cur = float(c.energy)
        drops.append(max(0.0, prev - cur))
        prev = cur
    return max(drops) if drops else 0.0


def run(base: Stream, mode: str, floor: float, cost: float) -> dict:
    c = clone_fast(base)
    c.rehearse_every = 0
    c.rng = np.random.default_rng(4242)
    if mode == "hold":
        c.actions.choose = lambda *a, **k: HOLD
    elif mode == "leave":
        c.actions.choose = lambda *a, **k: LEAVE
    else:
        c.actions.choose = lambda *a, **k: (
            HOLD if float(c.energy) - 2.0 * cost <= floor else LEAVE)
    seen, min_e, sum_t = set(), 1.0, 0.0
    for _ in range(STEPS):
        c.landscape.set_noise_amplitude(0.02 * c.exploration_gain)
        c.step()
        uid = c.detector.current_attractor
        if uid is not None:
            seen.add(int(uid))
        min_e = min(min_e, float(getattr(c, "energy", 0.0)))
        sum_t += sum(float(t.amount) for t in (c.drive.last or []))
    return {
        "mode": mode, "min_energy": round(min_e, 4),
        "final_energy": round(float(getattr(c, "energy", 0.0)), 4),
        "regions": len(seen), "edges": len(c.graph),
        "mean_tension": round(sum_t / STEPS, 5),
    }


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    base = Stream(read_config=True)
    assert persist.load_l5(base, name=CP.name)
    floor = load_floor()
    cost = estimate_leave_cost(base)
    rows = [run(base, m, floor, cost) for m in ("hold", "leave", "adaptive")]
    CP.unlink(missing_ok=True)
    hold = next(r for r in rows if r["mode"] == "hold")
    leave = next(r for r in rows if r["mode"] == "leave")
    ada = next(r for r in rows if r["mode"] == "adaptive")
    result = {
        "steps": STEPS,
        "floor_from_metabolism": floor,
        "max_leave_cost_per_step": round(cost, 6),
        "rows": rows,
        "adaptive_keeps_floor": bool(ada["min_energy"] >= floor),
        "adaptive_grows_more_than_hold": bool(
            ada["regions"] > hold["regions"] or ada["edges"] > hold["edges"]),
        "adaptive_cheaper_than_leave": bool(ada["min_energy"] > leave["min_energy"]),
        "note": "floor/cost 都来自她的配置和副本实测，不是新的手调常数。",
    }
    dest = Path("data/exp/adaptive_need_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 自适应双需求（副本 %d 步）==" % STEPS)
    print("floor", floor, "cost", round(cost, 6))
    for r in rows:
        print(f"  {r['mode']:8s}: min_e={r['min_energy']} final_e={r['final_energy']} "
              f"regions={r['regions']} edges={r['edges']} tension={r['mean_tension']}")
    for k in ("adaptive_keeps_floor", "adaptive_grows_more_than_hold",
              "adaptive_cheaper_than_leave"):
        print(f"  {k}: {result[k]}")
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
