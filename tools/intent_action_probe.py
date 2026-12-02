r"""workspace→intent→动作 闭环（副本，2026-12-02）。

- workspace 用自适应阈值（自己历史的 0.9 分位）；
- 无联盟 -> 无 intent -> 不动作（HOLD 作为身体静止）；
- 有联盟 -> select_intent -> HOLD/LEAVE。
看 floor/区域/leave/抑制率。

不接 L6/LLM/prompt；不改真机。

Run: .\.venv\Scripts\python.exe tools/intent_action_probe.py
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
from src.L5_cognition.coalition import CoalitionWorkspace  # noqa: E402
from src.L5_cognition.growth import GrowthNeed  # noqa: E402
from src.L5_cognition.intent import select_intent  # noqa: E402
from src.L5_cognition.sandbox import clone_fast  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

STEPS = 800
SEEDS = (81, 82, 83)
CP = Path("data/state/_intent_action.pkl")


def tension_sum(st: Stream) -> float:
    return sum(float(t.amount) for t in (st.drive.last or []))


def run(base: Stream, seed: int, adaptive: bool) -> dict:
    st = clone_fast(base)
    st.rehearse_every = 0
    st.rng = np.random.default_rng(seed)
    ws = CoalitionWorkspace(threshold=0.0, adaptive_threshold=adaptive)
    g = GrowthNeed()
    prev = {"tension": tension_sum(st)}
    seen, leaves, inhibited, min_e = set(), 0, 0, 1.0
    for _ in range(STEPS):
        cands = collect_candidates(st, prev, g)
        win = ws.compete(cands)
        intent = select_intent(win, float(getattr(st, "energy", 0.0)), 0.25, g.pressure)
        if intent is None:
            inhibited += 1
            a = HOLD
        else:
            a = LEAVE if intent.kind == "leave" else HOLD
        leaves += int(a == LEAVE)
        st.actions.choose = lambda *args, **kw: a
        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        before = set(seen)
        st.step()
        uid = st.detector.current_attractor
        new = uid is not None and int(uid) not in before
        if uid is not None:
            seen.add(int(uid))
        g.update(float(getattr(st, "energy", 0.0)), 0.25, new)
        min_e = min(min_e, float(getattr(st, "energy", 0.0)))
        prev["tension"] = tension_sum(st)
    return {"seed": seed, "adaptive": adaptive,
            "min_energy": round(min_e, 4), "regions": len(seen),
            "edges": len(st.graph), "leave_share": round(leaves / STEPS, 4),
            "inhibited": inhibited}


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    base = Stream(read_config=True)
    assert persist.load_l5(base, name=CP.name)
    rows = [run(base, s, a) for s in SEEDS for a in (False, True)]
    CP.unlink(missing_ok=True)
    result = {"steps": STEPS, "rows": rows,
              "note": "副本；自适应阈值抑制接到动作。"}
    dest = Path("data/exp/intent_action_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== intent→动作 ==")
    for r in rows:
        print(r)
    print(f"明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
