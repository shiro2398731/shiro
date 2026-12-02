r"""E1d：长期动作后果（副本，2026-12-02）。

同一个起点，强制 HOLD / LEAVE 跑不同 horizon，比较：
- 累计张力（越低越好）
- 终末能量/最低能量
- 到过区域数、记忆图边数（探索收益）

如果 HOLD 在所有维度都占优 -> 动作空间没有取舍，判断无从谈起。
不接 L6/LLM/prompt；不改真机。

Run: .\.venv\Scripts\python.exe tools/horizon_tradeoff_probe.py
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

HORIZONS = (50, 200, 500, 1000)
CP = Path("data/state/_horizon.pkl")


def run(base: Stream, action: int, horizon: int, seed: int) -> dict:
    c = clone_fast(base)
    c.rehearse_every = 0
    c.rng = np.random.default_rng(seed)
    c.actions.choose = lambda *a, **k: action
    seen = set()
    cumulative = 0.0
    min_energy = 1.0
    for _ in range(horizon):
        amp = 0.02 * c.exploration_gain
        c.landscape.set_noise_amplitude(amp)
        c.step()
        uid = c.detector.current_attractor
        if uid is not None:
            seen.add(int(uid))
        ts = getattr(c.drive, "last", None) or []
        cumulative += sum(float(t.amount) for t in ts)
        min_energy = min(min_energy, float(getattr(c, "energy", 0.0)))
    return {
        "action": "hold" if action == HOLD else "leave",
        "horizon": horizon,
        "cum_tension": round(cumulative, 4),
        "mean_tension": round(cumulative / horizon, 5),
        "final_energy": round(float(getattr(c, "energy", 0.0)), 5),
        "min_energy": round(min_energy, 5),
        "regions_visited": len(seen),
        "graph_edges": len(c.graph),
    }


def main() -> int:
    import numpy as np
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    base = Stream(read_config=True)
    assert persist.load_l5(base, name=CP.name)
    rows = []
    for h in HORIZONS:
        for action, name in ((HOLD, "hold"), (LEAVE, "leave")):
            rows.append(run(base, action, h, seed=9000 + h))
    CP.unlink(missing_ok=True)

    # 每个 horizon 比较：HOLD 是否在所有维度占优
    summary = []
    for h in HORIZONS:
        hold = next(r for r in rows if r["horizon"] == h and r["action"] == "hold")
        leave = next(r for r in rows if r["horizon"] == h and r["action"] == "leave")
        summary.append({
            "horizon": h,
            "hold": hold,
            "leave": leave,
            "hold_lower_tension": hold["mean_tension"] < leave["mean_tension"],
            "hold_higher_energy": hold["final_energy"] > leave["final_energy"],
            "leave_more_regions": leave["regions_visited"] > hold["regions_visited"],
            "leave_more_edges": leave["graph_edges"] > hold["graph_edges"],
            "tradeoff_exists": bool(
                (hold["mean_tension"] < leave["mean_tension"]
                 or hold["final_energy"] > leave["final_energy"])
                and (leave["regions_visited"] > hold["regions_visited"]
                     or leave["graph_edges"] > hold["graph_edges"]
                     or leave["mean_tension"] < hold["mean_tension"])),
        })
    result = {"horizons": HORIZONS, "summary": summary,
              "note": "副本强制动作；不是她真机经历。"}
    dest = Path("data/exp/horizon_tradeoff_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({"summary": result, "rows": rows},
                               ensure_ascii=False, indent=2), encoding="utf-8")
    print("== 长期动作后果 ==")
    for s in summary:
        h, l = s["hold"], s["leave"]
        print(f"  H={s['horizon']}: tension {h['mean_tension']} vs {l['mean_tension']} | "
              f"energy {h['final_energy']} vs {l['final_energy']} | "
              f"regions {h['regions_visited']} vs {l['regions_visited']} | "
              f"edges {h['graph_edges']} vs {l['graph_edges']} | "
              f"tradeoff={s['tradeoff_exists']}")
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
