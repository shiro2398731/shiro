r"""事件模式/情景记忆探针（2026-11-30，只读副本）。

只给 uid -> 5 个符号。这次把“事件之间的关系”也当成内容：
- repeat：同类事件、同样的点
- return：两事件之间折返
- change：换了点
- 再带当时的能量/注意分箱。

不接 L6、不输出人话；只量内容是否真的多起来。

Run: .\.venv\Scripts\python.exe tools\episode_memory_probe.py
"""

from __future__ import annotations

import json
import math
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.common import persist  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402
from src.L5_cognition.thought import ThoughtStream  # noqa: E402

STEPS = int(os.environ.get("SHIRO_EPISODE_STEPS", "1000"))
CP = Path("data/state/_episode.pkl")
KIND = {"notice": 0, "move": 1, "surprise": 2, "unresolved": 3}
REL = {"repeat": 0, "return": 1, "change": 2, "dwell": 3}


def relation(prev, cur) -> int:
    if prev is None:
        return REL["dwell"]
    pk, pa, pb = prev[0], prev[1], prev[2]
    ck, ca, cb = cur[0], cur[1], cur[2]
    if pk == ck and pa == ca and pb == cb:
        return REL["repeat"]
    if pk == ck and pa == cb and pb == ca:
        return REL["return"]
    if ca == pa or cb == pb:
        return REL["dwell"]
    return REL["change"]


def ctx(st: Stream, top_amount: float) -> tuple[int, int]:
    e = int(round(float(getattr(st, "energy", 1.0)) * 20))
    a = int(round(float(getattr(st.attention, "recent_bits", 0.0)) * 2))
    return e, a


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    st = Stream(read_config=True)
    assert persist.load_l5(st, name=CP.name)
    ts = ThoughtStream()
    prev = None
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
        ebin, abin = ctx(st, 0.0 if top is None else top.amount)

        tok = None
        if delta and st.workspace.history:
            ign = st.workspace.history[-1]
            tok = (KIND["notice"], int(ign.attractor_id), 0)
        elif cur is not None and nxt is not None and int(cur) != int(nxt):
            tok = (KIND["move"], int(cur), int(nxt))
        elif pred is not None and nxt is not None and int(pred) != int(nxt):
            tok = (KIND["surprise"], int(pred), int(nxt))
        elif top is not None:
            tok = (KIND["unresolved"], int(top.a), int(top.b))
        if tok is not None:
            rel = relation(prev, tok)
            ts.ingest("episode", (rel, prev[0] if prev else 4, tok[0], ebin, abin),
                      step, 1.0)
            prev = tok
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
    dest = Path("data/exp/episode_memory_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 情景/事件模式探针（副本 %d 步）==" % STEPS)
    print("  atoms:", out["atoms"], "expressed:", out["expressed"])
    print("  symbols:", out["symbols"][:15])
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
