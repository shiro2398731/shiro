r"""自适应 k 的 held-out 状态验证（副本，2026-12-02）。

4 个不同起始状态（不同动作历史），每个跑自适应 k；
与同状态 top1/top3 对照，检查 floor/区域是否稳定。
不接 L6/LLM/prompt；不改真机。

Run: .\.venv\Scripts\python.exe tools\adaptive_k_holdout.py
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

STEPS = 500
STATES = 4
CP = Path("data/state/_ak_holdout.pkl")


def floor() -> float:
    try:
        return float(json.loads(Path("data/state/metabolism.json").read_text(
            encoding="utf-8")).get("floor", 0.25))
    except (OSError, ValueError, TypeError):
        return 0.25


def tension_sum(st: Stream) -> float:
    return sum(float(t.amount) for t in (st.drive.last or []))


def make_state(base: Stream, i: int) -> Stream:
    c = clone_fast(base)
    c.rehearse_every = 0
    c.rng = np.random.default_rng(9000 + i)
    for j in range(i * 60):
        c.actions.choose = lambda *a, **k: LEAVE if j % 3 else HOLD
        c.landscape.set_noise_amplitude(0.02 * c.exploration_gain)
        c.step()
    return c


def run(state: Stream, mode: str, seed: int) -> dict:
    st = clone_fast(state)
    st.rehearse_every = 0
    st.rng = np.random.default_rng(seed)
    ws = CoalitionWorkspace()
    g = GrowthNeed()
    prev = {"tension": tension_sum(st)}
    hist: dict[str, list[float]] = {}
    seen, leaves, min_e = set(), 0, 1.0
    for _ in range(STEPS):
        cands = collect_candidates(st, prev, g)
        per = {n.key: max(0.0, float(n.activation)) for n in cands}
        if mode == "adaptive":
            active = 0
            for key, val in per.items():
                h = hist.setdefault(key, [])
                mean = sum(h[-32:]) / max(1, len(h[-32:]))
                if not h or val > mean:
                    active += 1
                h.append(val)
            k = max(1, active)
        else:
            k = 1 if mode == "top1" else 3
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
    return {"mode": mode, "seed": seed, "min_energy": round(min_e, 4),
            "regions": len(seen), "edges": len(st.graph),
            "leave_share": round(leaves / STEPS, 4)}


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    base = Stream(read_config=True)
    assert persist.load_l5(base, name=CP.name)
    states = [make_state(base, i) for i in range(STATES)]
    CP.unlink(missing_ok=True)
    rows = []
    for si, st in enumerate(states):
        for mode in ("top1", "top3", "adaptive"):
            rows.append({"state": si, **run(st, mode, 800 + si)})
    checks = []
    for si in range(STATES):
        a = [r for r in rows if r["state"] == si and r["mode"] == "adaptive"][0]
        h = [r for r in rows if r["state"] == si and r["mode"] == "top1"][0]
        t = [r for r in rows if r["state"] == si and r["mode"] == "top3"][0]
        checks.append({"state": si, "adaptive": a, "top1": h, "top3": t,
                       "keeps_floor": a["min_energy"] >= floor(),
                       "grows": (a["regions"] > h["regions"]
                                 or a["edges"] > h["edges"])})
    result = {"steps": STEPS, "checks": checks,
              "all_keep_floor": all(c["keeps_floor"] for c in checks),
              "all_grow": all(c["grows"] for c in checks),
              "note": "副本；自适应 k held-out。"}
    dest = Path("data/exp/adaptive_k_holdout.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 自适应 k held-out ==")
    for c in checks:
        a = c["adaptive"]
        print(f"  state={c['state']} keep={c['keeps_floor']} grow={c['grows']} "
              f"min_e={a['min_energy']} regions={a['regions']} leave={a['leave_share']}")
    print("all", result["all_keep_floor"], result["all_grow"])
    print(f"明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
