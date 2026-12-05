"""ActionValues tests (2026-12-05)."""
from __future__ import annotations

import os
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.action_values import ActionValues  # noqa: E402


def test_choose_available_and_learn():
    av = ActionValues([0, 1, 2], alpha=0.5, explore=0.0)
    rng = np.random.default_rng(1)
    a = av.choose([0, 1, 2], rng)
    assert a in (0, 1, 2)
    av.observe(2, 1.0)
    av.observe(2, 1.0)
    assert av.value[2] > 0
    assert av.count[2] == 2
    print("       choose/learn", av.value)


def test_no_bonus_for_recall():
    av = ActionValues([0, 1, 2], alpha=0.5, explore=0.0)
    assert av.value[2] == 0.0
    print("       recall starts neutral")


def test_learning_scale():
    av = ActionValues([0, 1, 2], alpha=0.5, explore=0.0)
    av.observe(2, 1.0, scale=0.0)
    assert av.value[2] == 0.0
    av.observe(2, 1.0, scale=1.0)
    assert av.value[2] > 0.0
    print("       scale=0 no learning; scale=1 learns")


if __name__ == "__main__":
    test_choose_available_and_learn()
    test_no_bonus_for_recall()
    test_learning_scale()
    print("\n3/3 passed")
