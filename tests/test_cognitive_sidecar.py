"""Cognitive sidecar integration test (2026-12-09)."""
from __future__ import annotations

import copy
import os
import pathlib
import shutil
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.common import persist  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

FIXTURE = pathlib.Path("data/state/l5_test_fixture.pkl")


def _base():
    st = Stream()
    assert persist.load_l5(st, name=FIXTURE.name)
    st.use_growth_drive = False
    return st


def test_cognitive_cycle_does_not_change_actions():
    off = _base()
    on = copy.deepcopy(off)
    off.rng = np.random.default_rng(7)
    on.rng = np.random.default_rng(7)
    on.use_cognitive_cycle = True
    for _ in range(30):
        off.landscape.set_noise_amplitude(0.02 * off.exploration_gain)
        on.landscape.set_noise_amplitude(0.02 * on.exploration_gain)
        off.step()
        on.step()
    assert on._action == off._action
    assert on.cognitive.step_count > 0
    assert on.cognitive.last_output is None
    print("       sidecar advances without changing L5 action")


if __name__ == "__main__":
    test_cognitive_cycle_does_not_change_actions()
    print("\n1/1 passed")
