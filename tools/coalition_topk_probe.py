r"""top-k 层候选广播（副本，2026-12-02）。

同一批层候选：
- 单赢家 vs top-3 广播；
比较每轮进入广播的**来源层数**，看 top-k 是不是只是把单来源堆多。
不接 L6/LLM/prompt；不改真机。

Run: .\.venv\Scripts\python.exe tools\coalition_topk_probe.py
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.common import persist  # noqa: E402
from src.L5_cognition.candidates import collect_candidates  # noqa: E402
from src.L5_cognition.coalition import (  # noqa: E402
    CoalitionWorkspace, top_coalitions,
)
from src.L5_cognition.growth import GrowthNeed  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

STEPS = 600
CP = Path("data/state/_coal_topk.pkl")


def tension_sum(st: Stream) -> float:
    return sum(float(t.amount) for t in (st.drive.last or []))


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    st = Stream(read_config=True)
    assert persist.load_l5(st, name=CP.name)
    ws = CoalitionWorkspace()
    g = GrowthNeed()
    prev = {"tension": tension_sum(st)}
    seen = set()
    stats = {1: [], 3: []}
    for _ in range(STEPS):
        cands = collect_candidates(st, prev, g)
        for k in (1, 3):
            wins = top_coalitions(ws, cands, k=k)
            sources = set()
            for w in wins:
                sources.update(n.key for n in w.nodes)
            stats[k].append(len(sources))
        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        before = set(seen)
        st.step()
        uid = st.detector.current_attractor
        new = uid is not None and int(uid) not in before
        if uid is not None:
            seen.add(int(uid))
        g.update(float(getattr(st, "energy", 0.0)),
                 float(json.loads(Path("data/state/metabolism.json").read_text(
                     encoding="utf-8")).get("floor", 0.25)), bool(new))
        prev["tension"] = tension_sum(st)
    CP.unlink(missing_ok=True)
    result = {
        "steps": STEPS,
        "top1_mean_sources": round(sum(stats[1]) / STEPS, 3),
        "top3_mean_sources": round(sum(stats[3]) / STEPS, 3),
        "top1_multi_rounds": sum(1 for x in stats[1] if x > 1),
        "top3_multi_rounds": sum(1 for x in stats[3] if x > 1),
        "top3_max_sources": max(stats[3], default=0),
        "note": "副本；top-k 层广播，不是 L6。",
    }
    dest = Path("data/exp/coalition_topk_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== top-k 层广播 ==")
    for k, v in result.items():
        print(f"  {k}: {v}")
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
