r"""E4：coalition 行为消融（副本，2026-12-02）。

对照三种读法：
- flat：所有节点都参与动作判断；
- competitive：只看 coalition 竞争的胜者；
- matched：随机取同大小的束（控制大小，不看显著性）。

动作规则保持同一套（安全且成长高 -> LEAVE，否则 HOLD），
所以差异只能来自“广播了哪些内容”。
不接 L6/LLM/prompt；不改真机。

Run: .\.venv\Scripts\python.exe tools/coalition_action_probe.py
"""

from __future__ import annotations

import json
import os
import random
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

STEPS = 1000
SEEDS = (31, 32, 33)
CP = Path("data/state/_coal_action.pkl")
THRESHOLD = 0.25


def floor() -> float:
    try:
        return float(json.loads(Path("data/state/metabolism.json").read_text(
            encoding="utf-8")).get("floor", 0.25))
    except (OSError, ValueError, TypeError):
        return 0.25


def nodes_for(st: Stream, g: GrowthNeed) -> list[ContentNode]:
    cur = st.detector.current_attractor
    pred = st.self_model.predict(int(cur)) if cur is not None else None
    nodes = []
    if cur is not None:
        nodes.append(ContentNode("cur", ("cur", int(cur)), 0.8, ("place", "self")))
    if pred is not None and cur is not None and int(pred) != int(cur):
        nodes.append(ContentNode("pred", ("pred", int(pred)), 0.6, ("place",)))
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
    rng = random.Random(seed)
    seen = set()
    min_e, leaves = 1.0, 0
    for _ in range(STEPS):
        safe = float(getattr(st, "energy", 0.0)) > floor() + 0.05
        nodes = nodes_for(st, g)
        w = ws.compete(nodes)
        if arm == "competitive":
            shown = set(n.key for n in w.nodes) if w else set()
        elif arm == "matched":
            k = len(w.nodes) if w else 1
            shown = {n.key for n in rng.sample(nodes, k)}
        else:
            shown = {n.key for n in nodes}
        # 同一动作规则，只能看 shown 里有没有 growth。
        a = LEAVE if (safe and "growth" in shown and g.pressure > THRESHOLD) else HOLD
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
            "leave_share": round(leaves / STEPS, 4)}


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    base = Stream(read_config=True)
    assert persist.load_l5(base, name=CP.name)
    rows = []
    for seed in SEEDS:
        for arm in ("flat", "competitive", "matched"):
            rows.append(run(base, arm, seed))
    CP.unlink(missing_ok=True)
    by = {(r["arm"], r["seed"]): r for r in rows}
    diffs = []
    for seed in SEEDS:
        f, c = by[("flat", seed)], by[("competitive", seed)]
        diffs.append({
            "seed": seed,
            "regions_flat_vs_comp": [f["regions"], c["regions"]],
            "leave_flat_vs_comp": [f["leave_share"], c["leave_share"]],
            "floor_flat_vs_comp": [f["min_energy"], c["min_energy"]],
            "different": (f["regions"] != c["regions"]
                          or abs(f["leave_share"] - c["leave_share"]) > 1e-6),
        })
    result = {"steps": STEPS, "rows": rows, "diffs": diffs,
              "note": "副本行为消融；动作规则相同，差异只来自可见内容。"}
    dest = Path("data/exp/coalition_action_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== coalition 行为消融 ==")
    for d in diffs:
        print(d)
    print(f"明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
