"""Memory-value action selection tests."""
from __future__ import annotations

import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.action import HOLD, LEAVE, RECALL  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402


def test_memory_values_choose_best_action():
    st = Stream(dim=8)
    st.calibrate(np.zeros((1, 8)))
    st.rng = np.random.default_rng(7)
    counts = {HOLD: 0, LEAVE: 0, RECALL: 0}
    for _ in range(200):
        st._memory_action_values = {"hold": -1.0, "leave": 1.0,
                                    "recall": 0.0}
        st._memory_action_steps = 1
        counts[st._choose_action()] += 1
    assert counts[LEAVE] > counts[HOLD]
    print(f"       memory values: {counts}")

    st._memory_action_values = {"hold": -1.0, "leave": 1.0,
                                "recall": 0.0}
    st._memory_action_steps = 3
    a1 = st._choose_action()
    a2 = st._choose_action()
    assert a1 == a2 == LEAVE
    print("       memory value persists for 3 steps")

    st._memory_action_values = {"hold": 1.0, "leave": 0.0,
                                "recall": 0.0}
    st._memory_action_steps = 1
    st._memory_avoid_action = "hold"
    assert st._choose_action() != HOLD
    print("       failed action is avoided")

    st._memory_action_values = {}
    st._memory_action_steps = 0
    st._memory_avoid_action = "hold"
    assert st._choose_action() != HOLD
    print("       failed action avoided without value table")

    st._memory_action_values = {}
    st._memory_action_steps = 0
    st._memory_preferred_action = "leave"
    assert st._choose_action() == LEAVE
    print("       best known action selected")

    st._memory_action_values = {}
    st._memory_action_steps = 0
    _prior_counts = {HOLD: 0, LEAVE: 0, RECALL: 0}
    for _ in range(100):
        st._memory_prior_action = "leave"
        _prior_counts[st._choose_action()] += 1
    assert _prior_counts[LEAVE] > 30
    print(f"       global action prior applied: {_prior_counts}")


if __name__ == "__main__":
    test_memory_values_choose_best_action()
    print("\n1/1 passed")
