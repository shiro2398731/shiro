"""Trace one live-like copy's leave targets and arrivals (read-only copy).

No docs; temporary diagnostic. It copies l5.pkl, never touches the live process.
"""

from __future__ import annotations

import pathlib
import shutil
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT))

from src.common import persist
from src.L5_cognition.stream import Stream


def main() -> int:
    src = pathlib.Path("data/state/l5.pkl")
    dst = pathlib.Path("data/state/_leave_trace.pkl")
    shutil.copyfile(src, dst)
    st = Stream(read_config=True)
    assert persist.load_l5(st, name=dst.name)
    st.use_growth_drive = True
    st.rng = np.random.default_rng(4242)

    rows = []
    orig = st.actions.direction

    def wrapped(*args, **kwargs):
        out = orig(*args, **kwargs)
        rows.append({"step": st._step_count,
                     "target": st.actions.last_target,
                     "preferred": kwargs.get("preferred_target"),
                     "home": None if st._home_x is None else round(
                         float(np.linalg.norm(np.asarray(st._st.x) - st._home_x)), 1)})
        return out

    st.actions.direction = wrapped
    seen = []
    for _ in range(200):
        before = st.detector.current_attractor
        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        st.step()
        after = st.detector.current_attractor
        if int(st._action) == 1:
            seen.append({"step": st._step_count,
                         "target": st.actions.last_target,
                         "uid_before": int(before) if before is not None else None,
                         "uid_after": int(after) if after is not None else None,
                         "new": bool(getattr(st, "_last_new_region", False)),
                         "energy": round(float(st.energy), 3),
                         "home": None if st._home_x is None else round(
                             float(np.linalg.norm(np.asarray(st._st.x) - st._home_x)), 1)})
    dst.unlink(missing_ok=True)
    print("leave_rows", len(seen))
    for r in seen[:20]:
        print(r)
    print("direction_rows", len(rows), "targets", rows[:10])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
