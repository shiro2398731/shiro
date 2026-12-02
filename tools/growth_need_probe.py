r"""成长需要驱动的副本策略（2026-12-02）。

规则只用她自己的状态：
- energy > floor + margin 且 growth.pressure > threshold -> LEAVE；
- 否则 HOLD；
- 每步根据“是否安全/是否到新区域”更新 GrowthNeed。

不接 LLM/prompt；不改真机；这是验证需要能不能驱动行为，不是最终学习策略。

Run: .\.venv\Scripts\python.exe tools\growth_need_probe.py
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

STEPS = 1000
SEEDS = (101, 202, 303)
CP = Path("data/state/_growth_need.pkl")
THRESHOLD = 0.25
MARGIN = 0.05


def floor() -> float:
    try:
        return float(json.loads(Path("data/state/metabolism.json").read_text(
            encoding="utf-8")).get("floor", 0.25))
    except (OSError, ValueError, TypeError):
        return 0.25


def run(base: Stream, mode: str, seed: int, floor_v: float) -> dict:
    c = clone_fast(base)
    c.rehearse_every = 0
    c.rng = np.random.default_rng(seed)
    g = GrowthNeed()
    seen = set()
    min_e = 1.0
    leaves = 0
    new_regions = 0
    for _ in range(STEPS):
        if mode == "hold":
            a = HOLD
        elif mode == "leave":
            a = LEAVE
        else:
            safe = float(getattr(c, "energy", 0.0)) > floor_v + MARGIN
            a = LEAVE if (safe and g.pressure > THRESHOLD) else HOLD
            leaves += int(a == LEAVE)
        c.actions.choose = lambda *args, **k: a
        c.landscape.set_noise_amplitude(0.02 * c.exploration_gain)
        before = set(seen)
        c.step()
        uid = c.detector.current_attractor
        new = uid is not None and int(uid) not in before
        if uid is not None:
            seen.add(int(uid))
            new_regions += int(new)
        min_e = min(min_e, float(getattr(c, "energy", 0.0)))
        if mode == "growth":
            g.update(float(getattr(c, "energy", 0.0)), floor_v, new)
    return {"mode": mode, "seed": seed, "min_energy": round(min_e, 4),
            "final_energy": round(float(getattr(c, "energy", 0.0)), 4),
            "regions": len(seen), "edges": len(c.graph),
            "leave_share": round(leaves / STEPS, 4) if mode == "growth" else None,
            "growth_pressure": round(g.pressure, 4) if mode == "growth" else None,
            "new_regions": new_regions}


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    base = Stream(read_config=True)
    assert persist.load_l5(base, name=CP.name)
    floor_v = floor()
    rows = []
    for seed in SEEDS:
        for mode in ("hold", "leave", "growth"):
            rows.append(run(base, mode, seed, floor_v))
    CP.unlink(missing_ok=True)
    checks = []
    for seed in SEEDS:
        h = next(r for r in rows if r["seed"] == seed and r["mode"] == "hold")
        g = next(r for r in rows if r["seed"] == seed and r["mode"] == "growth")
        checks.append({
            "seed": seed,
            "keeps_floor": g["min_energy"] >= floor_v,
            "grows": (g["regions"] > h["regions"] or g["edges"] > h["edges"]),
            "hold": h, "growth": g,
        })
    result = {"steps": STEPS, "floor": floor_v, "threshold": THRESHOLD,
              "margin": MARGIN, "checks": checks,
              "all_keep_floor": all(c["keeps_floor"] for c in checks),
              "all_grow": all(c["grows"] for c in checks),
              "note": "副本；成长需要驱动，不是最终学习策略。"}
    dest = Path("data/exp/growth_need_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 成长需要驱动 ==")
    for c in checks:
        g, h = c["growth"], c["hold"]
        print(f"  seed={c['seed']} floor={c['keeps_floor']} grow={c['grows']} "
              f"min_e={g['min_energy']} regions={g['regions']}/{h['regions']} "
              f"leave={g['leave_share']} pressure={g['growth_pressure']}")
    print(f"  all_keep_floor={result['all_keep_floor']} all_grow={result['all_grow']}")
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
