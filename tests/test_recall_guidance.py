"""Memory -> action target tests (2026-12-04)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L3_memory.recall import Recall  # noqa: E402
from src.L5_cognition.recall_guidance import (  # noqa: E402
    recalled_strength, recalled_target,
)


class _A:
    def __init__(self, uid):
        self.uid = uid


def test_picks_recalled_non_current():
    attrs = [_A(10), _A(20), _A(30)]
    r = Recall(path=[10, 30, 20], weights=[1.0, 0.5, 0.25])
    assert recalled_target(r, attrs, 10) == 30
    print("       recalled target 30")


def test_skips_current_and_invalid():
    attrs = [_A(10), _A(20)]
    r = Recall(path=[10, 10, 999, 20], weights=[1.0, .5, .2, .1])
    assert recalled_target(r, attrs, 10) == 20
    print("       skips current/invalid")


def test_empty_returns_none():
    assert recalled_target(None, [_A(1)], 1) is None
    assert recalled_target(Recall(path=[1], weights=[1.0]), [_A(1)], 1) is None
    print("       empty recall -> no target")


def test_recall_strength():
    assert recalled_strength(None) == 0.0
    assert recalled_strength(Recall(path=[1], weights=[1.0])) == 0.0
    s = recalled_strength(Recall(path=[1, 2, 3], weights=[1.0, .5, .25]))
    assert abs(s - .75) < 1e-9
    print("       recall strength", s)


if __name__ == "__main__":
    test_picks_recalled_non_current()
    test_skips_current_and_invalid()
    test_empty_returns_none()
    test_recall_strength()
    print("\n4/4 passed")
