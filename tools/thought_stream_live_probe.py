r"""把 ThoughtStream 接到真实 L5 事件（只读副本，2000 步）。

不是 L6。量：
- 她的事件流能形成多少思想原子；
- 她自己的工作空间竞争真正选出多少、沉默多少；
- 选中后有没有“表达”（仅记录符号，不输出人话）。

Run: .\.venv\Scripts\python.exe tools\thought_stream_live_probe.py
"""

from __future__ import annotations

import json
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

STEPS = int(os.environ.get("SHIRO_THOUGHT_STEPS", "2000"))
CP = Path("data/state/_thought_live.pkl")


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    st = Stream(read_config=True)
    assert persist.load_l5(st, name=CP.name)
    ts = ThoughtStream()
    prev_ign = int(st.workspace.total_ignitions)
    rows = []
    for step in range(STEPS):
        cur = st.detector.current_attractor
        pred = st.self_model.predict(int(cur)) if cur is not None else None
        st.landscape.set_noise_amplitude(0.1957)
        st.step()
        nxt = st.detector.current_attractor
        delta = int(st.workspace.total_ignitions) - prev_ign
        prev_ign = int(st.workspace.total_ignitions)

        # 先让旧思想衰减，再把这一步的新事件放进去，最后竞争。
        ts.decay(step)
        if delta and st.workspace.history:
            ign = st.workspace.history[-1]
            ts.ingest("notice", (int(ign.attractor_id),), step, float(ign.strength))
        if cur is not None and nxt is not None and int(cur) != int(nxt):
            ts.ingest("move", (int(cur), int(nxt)), step, 1.0)
        if pred is not None and nxt is not None and int(pred) != int(nxt):
            ts.ingest("surprise", (int(pred), int(nxt)), step, 1.0)
        tension = st.drive.last
        if tension:
            top = max(tension, key=lambda t: t.amount)
            ts.ingest("unresolved", (int(top.a), int(top.b)), step,
                      float(top.amount))
        chosen = ts.select()
        spoke = None
        if chosen is not None and ts.mark_expressed(chosen):
            spoke = chosen.symbol
        rows.append({
            "step": step,
            "atoms": len(ts.atoms),
            "chosen": None if chosen is None else chosen.symbol,
            "spoke": spoke,
        })
    CP.unlink(missing_ok=True)

    kinds = Counter(s.split(":", 1)[0] for s in ts.expressed)
    out = {
        "steps": STEPS,
        "atoms": len(ts.atoms),
        "expressed": len(ts.expressed),
        "expressed_kinds": dict(kinds),
        "silent_steps": sum(1 for r in rows if r["spoke"] is None),
        "sample": [r for r in rows if r["spoke"] is not None][:8],
    }
    dest = Path("data/exp/thought_stream_live_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({"summary": out, "expressed": sorted(ts.expressed),
                               "rows": rows}, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== ThoughtStream 接真实 L5（副本 %d 步）==" % STEPS)
    for k, v in out.items():
        if k != "sample":
            print(f"  {k}: {v}")
    print("  spoken:", sorted(ts.expressed)[:10])
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
