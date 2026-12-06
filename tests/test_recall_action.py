"""RECALL capability tests (2026-12-05)."""

from __future__ import annotations

import os
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.common import persist  # noqa: E402
from src.L5_cognition.action import RECALL  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402


def main() -> int:
    src = pathlib.Path("data/state/l5_test_fixture.pkl")
    if not src.exists():
        src = pathlib.Path("data/state/l5.pkl")
    st = Stream()
    assert persist.load_l5(st, name=src.name)
    st.use_focus = False
    st.force_action = RECALL
    before = st.detector.current_attractor
    st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
    st.step()
    print("action", st._action, "voluntary_recall",
          None if st._voluntary_recall is None else st._voluntary_recall.path)
    assert int(st._action) == RECALL
    assert st._voluntary_recall is not None
    assert len(st._voluntary_recall.path) >= 1
    print("1/1 passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
