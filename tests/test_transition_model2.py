"""Second-order transition model tests (2026-12-06)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.transition_model2 import SecondOrderTransitionModel  # noqa: E402


def test_context_learns():
    m = SecondOrderTransitionModel(kappa=2.0)
    for _ in range(5):
        m.update(1, 2, 3, 4)
    for _ in range(5):
        m.update(1, 2, 3, 5)
    assert m.best_next(1, 2, 3) in (4, 5)
    assert m.best_next(None, None, 3) is not None
    print("       second-order context/backoff")


if __name__ == "__main__":
    test_context_learns()
    print("\n1/1 passed")
