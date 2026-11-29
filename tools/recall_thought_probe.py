r"""回忆思想探针（只读副本，2026-11-29 夜）。

她的思想候选不只有当前位置：
- recall(path)：她自己的回忆引擎想起的一段路（首尾 uid + 长度）。

不接 L6、不输出人话；只量回忆能否带来比两个 uid 更多的思想。

Run: .\.venv\Scripts\python.exe tools/recall_thought_probe.py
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

STEPS = int(os.environ.get("SHIRO_RECALL_STEPS", "400"))
CP = Path("data/state/_recall_thought.pkl")


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    st = Stream(read_config=True)
    assert persist.load_l5(st, name=CP.name)
    ts = ThoughtStream()
    last_path = None
    for step in range(STEPS):
        st.landscape.set_noise_amplitude(0.1957)
        st.step()
        path = list(getattr(st._last_recall, "path", []) or [])
        if len(path) >= 2 and path != last_path:
            last_path = path
            ts.ingest("recall", (int(path[0]), int(path[-1]), len(path)), step, 1.0)
        ts.decay(step)
        chosen = ts.select()
        if chosen is not None:
            ts.mark_expressed(chosen)
    CP.unlink(missing_ok=True)

    kinds = Counter(s.split(":", 1)[0] for s in ts.expressed)
    out = {
        "steps": STEPS,
        "atoms": len(ts.atoms),
        "expressed": len(ts.expressed),
        "kinds": dict(kinds),
        "symbols": sorted(ts.expressed),
    }
    dest = Path("data/exp/recall_thought_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 回忆思想探针（副本 %d 步）==" % STEPS)
    for k, v in out.items():
        if k != "symbols":
            print(f"  {k}: {v}")
    print("  symbols:", out["symbols"][:10])
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
