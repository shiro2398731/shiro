"""A/B: does a recalled path change the leave target on the same state?

Read-only copy; no live process touched. It clones the loaded stream, keeps
home/target/recall fixed, and calls _apply_leave with guidance off/on.
"""

from __future__ import annotations

import copy
import pathlib
import shutil
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.common import persist
from src.L5_cognition.recall_guidance import recalled_target
from src.L5_cognition.stream import Stream


def main() -> int:
    dst = pathlib.Path("data/state/_recall_ab.pkl")
    shutil.copyfile("data/state/l5.pkl", dst)
    st = Stream(read_config=True)
    assert persist.load_l5(st, name=dst.name)
    st.use_growth_drive = True
    st.rng = np.random.default_rng(9191)
    for _ in range(60):
        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        st.step()
        if st._last_recall is not None and len(st._last_recall.path) >= 2:
            break
    dst.unlink(missing_ok=True)
    recall = st._last_recall
    print("recall_path", None if recall is None else recall.path)
    print("current_uid", st.detector.current_attractor)
    print("helper", recalled_target(recall, st.landscape.state_space.attractors(),
                                    st.detector.current_attractor))
    if recall is None or len(recall.path) < 2:
        print("NO_RECALL")
        return 1

    def trial(use: bool):
        c = copy.deepcopy(st)
        c.use_growth_drive = True
        c.use_recall_guidance = use
        c._leave_target = None
        c._last_recall = recall
        c.force_action = None
        c._home_x = copy.deepcopy(st._home_x)
        before = np.asarray(c._st.x, dtype=float).copy()
        c._apply_leave()
        after = np.asarray(c._st.x, dtype=float)
        return {"target": c._leave_target,
                "chosen": c.actions.last_target,
                "moved": float(np.linalg.norm(after - before)),
                "recall_target": c._last_recall_target}

    off, on = trial(False), trial(True)
    print("off", off)
    print("on", on)
    print("CHANGED", off["target"] != on["target"] or off["chosen"] != on["chosen"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
