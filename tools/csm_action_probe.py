r"""E5：工作记忆版 coalition 行为（副本，2026-12-02）。

对照：
- no_wm：每步只用当前节点；
- wm：节点先进工作记忆（衰减/刷新），coalition 从记忆里取，
  看在后续循环里“还留着”的内容会不会改变动作。

动作规则相同（安全且 growth 可见/高 -> LEAVE）。
不接 L6/LLM/prompt；不改真机。

Run: .\.venv\Scripts\python.exe tools/csm_action_probe.py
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
from src.L5_cognition.coalition import CoalitionWorkspace, ContentNode  # noqa: E402
from src.L5_cognition.growth import GrowthNeed  # noqa: E402
from src.L5_cognition.sandbox import clone_fast  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402
from src.L5_cognition.working_memory import WorkingMemory  # noqa: E402

STEPS = 800
SEEDS = (41, 42, 43)
CP = Path("data/state/_csm_action.pkl")
GROWTH_THRESHOLD = 0.25


def floor() -> float:
    try:
        return float(json.loads(Path("data/state/metabolism.json").read_text(
            encoding="utf-8")).get("floor", 0.25))
    except (OSError, ValueError, TypeError):
        return 0.25


def current_nodes(st: Stream, g: GrowthNeed) -> list[ContentNode]:
    cur = st.detector.current_attractor
    nodes = []
    if cur is not None:
        nodes.append(ContentNode("cur", ("cur", int(cur)), 0.8, ("place", "self")))
    ts = st.drive.last or []
    if ts:
        top = max(ts, key=lambda t: t.amount)
        nodes.append(ContentNode("tension", ("tension", int(top.a), int(top.b)),
                                 min(1.0, float(top.amount) / 100.0), ("body",)))
    nodes.append(ContentNode("growth", ("growth", round(g.pressure, 2)),
                             g.pressure, ("growth", "self")))
    return nodes


def run(base: Stream, arm: str, seed: int) -> dict:
    st = clone_fast(base)
    st.rehearse_every = 0
    st.rng = np.random.default_rng(seed)
    g = GrowthNeed()
    ws = CoalitionWorkspace()
    wm = WorkingMemory(capacity=24, decay=0.85, floor=0.05, ttl=24)
    seen, leaves, min_e = set(), 0, 1.0
    for step in range(STEPS):
        add = current_nodes(st, g)
        for n in add:
            wm.add(n.key, n.content, n.activation, n.tags, step)
        wm.decay(step)
        pool = ([ContentNode(i.key, i.content, i.activation, i.tags)
                 for i in wm.items()] if arm == "wm" else add)
        win = ws.compete(pool)
        shown = {n.key for n in win.nodes} if win else set()
        safe = float(getattr(st, "energy", 0.0)) > floor() + 0.05
        a = LEAVE if (safe and "growth" in shown and g.pressure > GROWTH_THRESHOLD) else HOLD
        leaves += int(a == LEAVE)
        st.actions.choose = lambda *args, **k: a
        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        before = set(seen)
        st.step()
        uid = st.detector.current_attractor
        new = uid is not None and int(uid) not in before
        if uid is not None:
            seen.add(int(uid))
        g.update(float(getattr(st, "energy", 0.0)), floor(), new)
        min_e = min(min_e, float(getattr(st, "energy", 0.0)))
    return {"arm": arm, "seed": seed, "min_energy": round(min_e, 4),
            "regions": len(seen), "edges": len(st.graph),
            "leave_share": round(leaves / STEPS, 4),
            "wm_items": len(wm.items())}


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    base = Stream(read_config=True)
    assert persist.load_l5(base, name=CP.name)
    rows = [run(base, arm, seed) for seed in SEEDS for arm in ("no_wm", "wm")]
    CP.unlink(missing_ok=True)
    by = {(r["arm"], r["seed"]): r for r in rows}
    diffs = []
    for seed in SEEDS:
        a, b = by[("no_wm", seed)], by[("wm", seed)]
        diffs.append({
            "seed": seed,
            "regions": [a["regions"], b["regions"]],
            "leave": [a["leave_share"], b["leave_share"]],
            "floor": [a["min_energy"], b["min_energy"]],
            "different": (a["regions"] != b["regions"]
                          or abs(a["leave_share"] - b["leave_share"]) > 1e-6),
        })
    result = {"steps": STEPS, "rows": rows, "diffs": diffs,
              "note": "副本；工作记忆版 coalition，动作规则相同。"}
    dest = Path("data/exp/csm_action_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 工作记忆 coalition 行为 ==")
    for d in diffs:
        print(d)
    print(f"明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
