r"""E1i：自适应双需求稳定性（副本，2026-12-02）。

3 个噪声种子 × 2000 步：
- 每次最低能量 >= 代谢 floor；
- 每次区域/边 >= 同种子 HOLD-only；
- 记录违反 floor 的步数。

只读副本；不改真机；不接 L6/LLM/prompt。

Run: .\.venv\Scripts\python.exe tools\dual_need_stability.py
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

STEPS = 2000
SEEDS = (11, 22, 33)
CP = Path("data/state/_dual_stability.pkl")


def load_floor() -> float:
    try:
        d = json.loads(Path("data/state/metabolism.json").read_text(encoding="utf-8"))
        return float(d.get("floor", 0.25))
    except (OSError, ValueError, TypeError):
        return 0.25


def leave_cost(base: Stream) -> float:
    c = clone_fast(base)
    c.rehearse_every = 0
    c.rng = np.random.default_rng(999)
    c.actions.choose = lambda *a, **k: LEAVE
    prev, worst = float(c.energy), 0.0
    for _ in range(20):
        c.landscape.set_noise_amplitude(0.02 * c.exploration_gain)
        c.step()
        cur = float(c.energy)
        worst = max(worst, max(0.0, prev - cur))
        prev = cur
    return worst


def run(base: Stream, mode: str, seed: int, floor: float, cost: float) -> dict:
    c = clone_fast(base)
    c.rehearse_every = 0
    c.rng = np.random.default_rng(seed)
    if mode == "hold":
        c.actions.choose = lambda *a, **k: HOLD
    else:
        c.actions.choose = lambda *a, **k: (
            HOLD if float(c.energy) - 2.0 * cost <= floor else LEAVE)
    seen, min_e, violations = set(), 1.0, 0
    for _ in range(STEPS):
        c.landscape.set_noise_amplitude(0.02 * c.exploration_gain)
        c.step()
        uid = c.detector.current_attractor
        if uid is not None:
            seen.add(int(uid))
        e = float(getattr(c, "energy", 0.0))
        min_e = min(min_e, e)
        if e < floor:
            violations += 1
    return {"mode": mode, "seed": seed,
            "min_energy": round(min_e, 4),
            "energy_violations": violations,
            "regions": len(seen), "edges": len(c.graph)}


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    base = Stream(read_config=True)
    assert persist.load_l5(base, name=CP.name)
    floor = load_floor()
    cost = leave_cost(base)
    rows = []
    for seed in SEEDS:
        rows.append(run(base, "hold", seed, floor, cost))
        rows.append(run(base, "adaptive", seed, floor, cost))
    CP.unlink(missing_ok=True)

    checks = []
    for seed in SEEDS:
        h = next(r for r in rows if r["seed"] == seed and r["mode"] == "hold")
        a = next(r for r in rows if r["seed"] == seed and r["mode"] == "adaptive")
        checks.append({
            "seed": seed,
            "keeps_floor": a["energy_violations"] == 0,
            "grows_more": (a["regions"] > h["regions"] or a["edges"] > h["edges"]),
            "hold": h, "adaptive": a,
        })
    result = {
        "steps": STEPS, "floor": floor, "leave_cost": round(cost, 6),
        "seeds": list(SEEDS), "checks": checks,
        "all_keep_floor": all(c["keeps_floor"] for c in checks),
        "all_grow_more": all(c["grows_more"] for c in checks),
        "note": "副本稳定性；不是真机行为。",
    }
    dest = Path("data/exp/dual_need_stability.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 双需求稳定性 ==")
    for c in checks:
        a, h = c["adaptive"], c["hold"]
        print(f"  seed={c['seed']}: keep={c['keeps_floor']} grow={c['grows_more']} "
              f"min_e={a['min_energy']} regions={a['regions']}/{h['regions']}")
    print(f"  all_keep_floor={result['all_keep_floor']} "
          f"all_grow_more={result['all_grow_more']}")
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
