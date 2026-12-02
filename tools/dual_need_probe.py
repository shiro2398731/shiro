r"""E1g：双需求策略（副本，2026-12-02）。

白默：既要稳态存在演化，又要成长/可能性。
不做单目标 α；做一个双需求策略：
- 稳态：energy <= safe_floor 时 HOLD（先守住存在）；
- 成长：energy > safe_floor 时 LEAVE（去探索）；
- 到低能量再回 HOLD，形成短程探索/恢复循环。

对比 HOLD-only / LEAVE-only，看能否同时：
- 最低能量不低于 floor；
- 到过区域/图边多于 HOLD-only。

只读副本；不改真机；不接 L6/LLM/prompt。

Run: .\.venv\Scripts\python.exe tools/dual_need_probe.py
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
SAFE_FLOOR = 0.60
POLICY_MARGIN = 0.05
CP = Path("data/state/_dual_need.pkl")


def run(base: Stream, mode: str) -> dict:
    c = clone_fast(base)
    c.rehearse_every = 0
    c.rng = np.random.default_rng(4242)
    if mode == "hold":
        c.actions.choose = lambda *a, **k: HOLD
    elif mode == "leave":
        c.actions.choose = lambda *a, **k: LEAVE
    else:
        # 双需求：能量低于安全线+余量 -> 守；否则 -> 探索。
        c.actions.choose = lambda *a, **k: (
            HOLD if c.energy <= SAFE_FLOOR + POLICY_MARGIN else LEAVE)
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
        "mode": mode,
        "min_energy": round(min_e, 4),
        "final_energy": round(float(getattr(c, "energy", 0.0)), 4),
        "regions": len(seen),
        "edges": len(c.graph),
        "mean_tension": round(sum_t / STEPS, 5),
    }


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    base = Stream(read_config=True)
    assert persist.load_l5(base, name=CP.name)
    rows = [run(base, m) for m in ("hold", "leave", "dual")]
    CP.unlink(missing_ok=True)
    dual = next(r for r in rows if r["mode"] == "dual")
    hold = next(r for r in rows if r["mode"] == "hold")
    leave = next(r for r in rows if r["mode"] == "leave")
    result = {
        "steps": STEPS,
        "safe_floor": SAFE_FLOOR,
        "policy_margin": POLICY_MARGIN,
        "rows": rows,
        "dual_keeps_floor": bool(dual["min_energy"] >= SAFE_FLOOR),
        "dual_grows_more_than_hold": bool(
            dual["regions"] > hold["regions"] or dual["edges"] > hold["edges"]),
        "dual_cheaper_than_leave": bool(dual["min_energy"] > leave["min_energy"]),
        "note": "副本双需求策略；floor 是安全约束，不是替她定的快感。",
    }
    dest = Path("data/exp/dual_need_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 双需求策略（副本 %d 步）==" % STEPS)
    for r in rows:
        print(f"  {r['mode']:5s}: min_e={r['min_energy']} final_e={r['final_energy']} "
              f"regions={r['regions']} edges={r['edges']} tension={r['mean_tension']}")
    for k in ("dual_keeps_floor", "dual_grows_more_than_hold", "dual_cheaper_than_leave"):
        print(f"  {k}: {result[k]}")
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
