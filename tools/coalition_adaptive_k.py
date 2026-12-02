r"""自适应 k（副本，2026-12-02）。

k 不是手设：每个来源维护自己的 activation 历史；
当前 activation 高于自己近期均值的来源数量，就是 k（至少 1）。
然后 top-k 广播，动作规则相同。

对照固定 top1/top3；不接 L6/LLM/prompt；不改真机。

Run: .\.venv\Scripts\python.exe tools/coalition_adaptive_k.py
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
SEEDS = (61, 62, 63)
CP = Path("data/state/_adaptive_k.pkl")


def floor() -> float:
    try:
        return float(json.loads(Path("data/state/metabolism.json").read_text(
            encoding="utf-8")).get("floor", 0.25))
    except (OSError, ValueError, TypeError):
        return 0.25


def tension_sum(st: Stream) -> float:
    return sum(float(t.amount) for t in (st.drive.last or []))


def run(base: Stream, mode: str, seed: int) -> dict:
    st = clone_fast(base)
    st.rehearse_every = 0
    st.rng = np.random.default_rng(seed)
    ws = CoalitionWorkspace()
    g = GrowthNeed()
    prev = {"tension": tension_sum(st)}
    hist: dict[str, list[float]] = {}
    seen, leaves, min_e = set(), 0, 1.0
    ks = []
    for step in range(STEPS):
        cands = collect_candidates(st, prev, g)
        per_source: dict[str, float] = {}
        for n in cands:
            per_source[n.key] = max(per_source.get(n.key, 0.0), float(n.activation))
        if mode == "adaptive":
            active = 0
            for key, val in per_source.items():
                h = hist.setdefault(key, [])
                mean = sum(h[-32:]) / max(1, len(h[-32:]))
                if not h or val > mean:
                    active += 1
                h.append(val)
            k = max(1, active)
        else:
            k = 1 if mode == "top1" else 3
        ks.append(k)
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
            "leave_share": round(leaves / STEPS, 4),
            "mean_k": round(float(np.mean(ks)), 3),
            "max_k": max(ks)}


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    base = Stream(read_config=True)
    assert persist.load_l5(base, name=CP.name)
    rows = [run(base, m, seed) for seed in SEEDS for m in ("top1", "top3", "adaptive")]
    CP.unlink(missing_ok=True)
    result = {"steps": STEPS, "rows": rows,
              "note": "副本；k 由各来源相对自己历史的超均值数量决定。"}
    dest = Path("data/exp/coalition_adaptive_k.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 自适应 k ==")
    for r in rows:
        print(r)
    print(f"明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
