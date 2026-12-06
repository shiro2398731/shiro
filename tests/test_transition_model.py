"""Interpolated transition model tests (2026-12-06)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.transition_model import InterpolatedTransitionModel  # noqa: E402


def test_context_prefers_seen_next():
    m = InterpolatedTransitionModel(kappa=2.0)
    for _ in range(10):
        m.update(1, 2, 3)
    for _ in range(10):
        m.update(1, 2, 4)
    m.update(9, 2, 3)
    assert m.best_next(1, 2) in (3, 4)
    assert m.best_next(None, 2) in (3, 4)
    print("       context/backoff prediction")


def test_prediction_is_distribution():
    m = InterpolatedTransitionModel(kappa=2.0)
    m.update(1, 2, 3)
    p = m.predict(1, 2)
    assert abs(sum(p.values()) - 1.0) < 1e-9
    print("       distribution sums to 1")


if __name__ == "__main__":
    test_context_prefers_seen_next()
    test_prediction_is_distribution()
    print("\n2/2 passed")
