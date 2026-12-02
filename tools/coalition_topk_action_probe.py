r"""top-k 广播对行为的影响（副本，2026-12-02）。

同一状态、同一动作规则：
- top1：只有最大 coalition 可见；
- top3：前三 coalition 都可见。
看广播宽度是否改变 floor/区域/leave；不接 L6、不改真机。

Run: .\.venv\Scripts\python.exe tools/coalition_topk_action_probe.py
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
from src.L5_cognition.candidates import collect_candidates  # noqa: E402
from src.L5_cognition.coalition import CoalitionWorkspace, top_coalitions  # noqa: E402
from src.L5_cognition.growth import GrowthNeed  # noqa: E402
from src.L5_cognition.sandbox import clone_fast  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

STEPS = 800
SEEDS = (51, 52, 53)
CP = Path("data/state/_coal_topk_action.pkl")


def floor() -> float:
    try:
        return float(json.loads(Path("data/state/metabolism.json").read_text(
            encoding="utf-8")).get("floor", 0.25))
    except (OSError, ValueError, TypeError):
        return 0.25


def tension_sum(st: Stream) -> float:
    return sum(float(t.amount) for t in (st.drive.last or []))


def run(base: Stream, k: int, seed: int) -> dict:
    st = clone_fast(base)
    st.rehearse_every = 0
    st.rng = np.random.default_rng(seed)
    ws = CoalitionWorkspace()
    g = GrowthNeed()
    prev = {"tension": tension_sum(st)}
    seen, leaves, min_e = set(), 0, 1.0
    for step in range(STEPS):
        cands = collect_candidates(st, prev, g)
        wins = top_coalitions(ws, cands, k=k)
        shown = set()
        for w in wins:
            shown.update(n.key for n in w.nodes)
        safe = float(getattr(st, "energy", 0.0)) > floor() + 0.05
        a = LEAVE if (safe and "L4.growth" in shown and g.pressure > 0.25) else HOLD
        leaves += int(a == LEAVE)
        st.actions.choose = lambda *args, **kw: a
        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        before = set(seen)
        st.step()
        uid = st.detector.current_attractor
        new = uid is not None and int(uid) not in before
        if uid is not None:
            seen.add(int(uid))
        g.update(float(getattr(st, "energy", 0.0)), floor(), new)
        min_e = min(min_e, float(getattr(st, "energy", 0.0)))
        prev["tension"] = tension_sum(st)
    return {"k": k, "seed": seed, "min_energy": round(min_e, 4),
            "regions": len(seen), "edges": len(st.graph),
            "leave_share": round(leaves / STEPS, 4)}


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    base = Stream(read_config=True)
    assert persist.load_l5(base, name=CP.name)
    rows = [run(base, k, seed) for seed in SEEDS for k in (1, 3)]
    CP.unlink(missing_ok=True)
    by = {(r["k"], r["seed"]): r for r in rows}
    checks = []
    for seed in SEEDS:
        a, b = by[(1, seed)], by[(3, seed)]
        checks.append({"seed": seed,
                       "regions": [a["regions"], b["regions"]],
                       "leave": [a["leave_share"], b["leave_share"]],
                       "floor": [a["min_energy"], b["min_energy"]],
                       "different": (a["regions"] != b["regions"]
                                     or abs(a["leave_share"] - b["leave_share"]) > 1e-6)})
    result = {"steps": STEPS, "rows": rows, "checks": checks,
              "note": "副本；top-k 广播行为对照。"}
    dest = Path("data/exp/coalition_topk_action_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== top-k 广播行为 ==")
    for c in checks:
        print(c)
    print(f"明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
