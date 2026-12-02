r"""多层候选 + coalition（副本，2026-12-02）。

每层只读提交候选；工作空间竞争广播。统计：
- 每次广播来自几个层；
- 多少种不同组合；
- 是否形成多内容束。

不接 L6/LLM/prompt；不改真机。

Run: .\.venv\Scripts\python.exe tools/coalition_layers_probe.py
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
from src.L5_cognition.coalition import CoalitionWorkspace  # noqa: E402
from src.L5_cognition.growth import GrowthNeed  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

STEPS = 600
CP = Path("data/state/_coal_layers.pkl")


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
    broadcasts = []
    for _ in range(STEPS):
        cands = collect_candidates(st, prev, g)
        w = ws.compete(cands)
        if w is not None:
            broadcasts.append({"n": len(w.nodes),
                               "sources": sorted(n.key for n in w.nodes),
                               "activation": round(w.activation, 3)})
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
    multi = sum(1 for r in broadcasts if r["n"] > 1)
    result = {
        "steps": STEPS, "broadcasts": len(broadcasts),
        "multi_source": multi, "single_source": len(broadcasts) - multi,
        "distinct_combinations": len({str(r["sources"]) for r in broadcasts}),
        "max_sources": max((r["n"] for r in broadcasts), default=0),
        "sample": broadcasts[:6],
        "note": "副本；层内候选+coalition，不是 L6。",
    }
    dest = Path("data/exp/coalition_layers_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 多层候选 + coalition ==")
    for k, v in result.items():
        if k != "sample":
            print(f"  {k}: {v}")
    print("  sample:", result["sample"][:3])
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
