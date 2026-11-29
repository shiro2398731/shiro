r"""破环副本探针（2026-11-29）。

她 2000 步只有 2 个区域/1 个张力对。怀疑：_leave_target 持久化 + 一步一个 scale。
在副本上试几种结构变量，量终于能到几个区域、几个张力对。

模式：
- baseline
- no_target：每步清 _leave_target（不持久）
- far：强制 prefer_far=True
- scale2：自己的步长 ×2
- far_scale2：两者

Run: .\.venv\Scripts\python.exe tools/loop_break_probe.py
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.common import persist  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

STEPS = 800
FIXED = Path("data/state/_audit_loop_fixed.pkl")


def run(mode: str):
    cp = Path("data/state/_audit_loop.pkl")
    shutil.copyfile(FIXED, cp)
    st = Stream(read_config=True)
    assert persist.load_l5(st, name=cp.name)
    if mode in ("far", "far_scale2"):
        _orig = st.actions.direction

        def direction(*args, **kw):
            kw["prefer_far"] = True
            return _orig(*args, **kw)
        st.actions.direction = direction
    if mode in ("scale2", "far_scale2"):
        _sc = st._own_scale

        def own_scale():
            v = _sc()
            return None if v is None else float(v) * 2.0
        st._own_scale = own_scale
    seen = set()
    pairs = set()
    for _ in range(STEPS):
        if mode == "no_target":
            st._leave_target = None
        st.landscape.set_noise_amplitude(0.1957)
        st.step()
        uid = st.detector.current_attractor
        if uid is not None:
            seen.add(int(uid))
        ts = st.drive.last
        if ts:
            top = max(ts, key=lambda t: t.amount)
            pairs.add((int(top.a), int(top.b)))
    cp.unlink(missing_ok=True)
    return {"regions": len(seen), "tension_pairs": len(pairs), "steps": STEPS}


def main() -> int:
    if not FIXED.exists():
        shutil.copyfile(Path("data/state/l5.pkl"), FIXED)
    for m in ("baseline", "no_target", "far", "scale2", "far_scale2"):
        print(m, run(m))
    return 0


if __name__ == "__main__":
    sys.exit(main())
