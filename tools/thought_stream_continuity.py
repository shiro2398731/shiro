r"""思想流跨冷启动（只读副本，2026-11-29 夜）。

两段各 200 步，中间 ThoughtStream 序列化/反序列化一次：
- 第一段表达过的符号必须还在；
- 第二段继续从没表达过的思想里选；
- 不接 L6、不写人话。

Run: .\.venv\Scripts\python.exe tools/thought_stream_continuity.py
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
from src.L5_cognition.stream import Stream  # noqa: E402
from src.L5_cognition.thought import ThoughtStream  # noqa: E402

SEG = 200
CP = Path("data/state/_thought_cont.pkl")


def feed(st: Stream, ts: ThoughtStream, start: int, steps: int) -> None:
    prev_ign = int(st.workspace.total_ignitions)
    for step in range(start, start + steps):
        cur = st.detector.current_attractor
        pred = st.self_model.predict(int(cur)) if cur is not None else None
        st.landscape.set_noise_amplitude(0.1957)
        st.step()
        nxt = st.detector.current_attractor
        delta = int(st.workspace.total_ignitions) - prev_ign
        prev_ign = int(st.workspace.total_ignitions)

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
        if chosen is not None:
            ts.mark_expressed(chosen)


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    st = Stream(read_config=True)
    assert persist.load_l5(st, name=CP.name)
    ts = ThoughtStream()
    feed(st, ts, 0, SEG)
    before = set(ts.expressed)
    saved = json.loads(json.dumps(ts.to_dict()))

    # cold start: same process, new object; l5 state persisted separately
    ts2 = ThoughtStream.from_dict(saved)
    after = set(ts2.expressed)
    feed(st, ts2, SEG, SEG)
    final = set(ts2.expressed)
    CP.unlink(missing_ok=True)

    out = {
        "segment_steps": SEG,
        "expressed_before": len(before),
        "restored": len(after),
        "retained_all": before <= after,
        "expressed_final": len(final),
        "new_after_restart": len(final - after),
        "atoms_final": len(ts2.atoms),
        "symbols": sorted(final),
    }
    dest = Path("data/exp/thought_stream_continuity.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 思想流跨冷启动（副本）==")
    for k, v in out.items():
        if k != "symbols":
            print(f"  {k}: {v}")
    print("  symbols:", sorted(final))
    print(f"  明细: {dest}")
    return 0 if out["retained_all"] else 1


if __name__ == "__main__":
    sys.exit(main())
