r"""经历原子探针（只读副本，2026-11-29 夜）。

假设：只给 uid 的思想太少；把事件 + 当时的内感受（能量/注意/张力）
一起打包成“经历原子”，内容会多一些。

不是 L6；不输出人话；只量不同经历/选择。

Run: .\.venv\Scripts\python.exe tools\experience_atom_probe.py
"""

from __future__ import annotations

import json
import math
import os
import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.common import persist  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402
from src.L5_cognition.thought import ThoughtStream  # noqa: E402

STEPS = int(os.environ.get("SHIRO_EXP_STEPS", "500"))
CP = Path("data/state/_exp_atom.pkl")
EVENT_ID = {"notice": 0, "move": 1, "surprise": 2, "unresolved": 3}


def bins(st: Stream, top_amount: float) -> tuple[int, int, int]:
    e = int(round(float(getattr(st, "energy", 1.0)) * 20))
    a = int(round(float(getattr(st.attention, "recent_bits", 0.0)) * 2))
    t = int(round(math.log10(max(float(top_amount), 1.0)) * 10))
    return e, a, t


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    st = Stream(read_config=True)
    assert persist.load_l5(st, name=CP.name)
    ts = ThoughtStream()
    prev_ign = int(st.workspace.total_ignitions)
    for step in range(STEPS):
        cur = st.detector.current_attractor
        pred = st.self_model.predict(int(cur)) if cur is not None else None
        st.landscape.set_noise_amplitude(0.1957)
        st.step()
        nxt = st.detector.current_attractor
        delta = int(st.workspace.total_ignitions) - prev_ign
        prev_ign = int(st.workspace.total_ignitions)
        tension = st.drive.last
        top = max(tension, key=lambda t: t.amount) if tension else None
        ctx = bins(st, 0.0 if top is None else top.amount)

        if delta and st.workspace.history:
            ign = st.workspace.history[-1]
            ts.ingest("experience", (EVENT_ID["notice"], int(ign.attractor_id), 0) + ctx,
                      step, 1.0)
        if cur is not None and nxt is not None and int(cur) != int(nxt):
            ts.ingest("experience", (EVENT_ID["move"], int(cur), int(nxt)) + ctx,
                      step, 1.0)
        if pred is not None and nxt is not None and int(pred) != int(nxt):
            ts.ingest("experience", (EVENT_ID["surprise"], int(pred), int(nxt)) + ctx,
                      step, 1.0)
        if top is not None:
            ts.ingest("experience", (EVENT_ID["unresolved"], int(top.a), int(top.b)) + ctx,
                      step, 1.0)
        ts.decay(step)
        chosen = ts.select(min_history=4)
        if chosen is not None:
            ts.mark_expressed(chosen)
    CP.unlink(missing_ok=True)

    out = {
        "steps": STEPS,
        "atoms": len(ts.atoms),
        "expressed": len(ts.expressed),
        "symbols": sorted(ts.expressed),
    }
    dest = Path("data/exp/experience_atom_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 经历原子探针（副本 %d 步）==" % STEPS)
    print("  atoms:", out["atoms"], "expressed:", out["expressed"])
    print("  symbols:", out["symbols"][:12])
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
