"""Change-gate tests (2026-12-06)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.change_gate import OnlineLogisticGate  # noqa: E402


def test_learns_separable_signal():
    g = OnlineLogisticGate(2, lr=0.2)
    for _ in range(200):
        g.update([1.0, 0.0], 0)
        g.update([0.0, 1.0], 1)
    assert g.predict_proba([1.0, 0.0]) < 0.5
    assert g.predict_proba([0.0, 1.0]) > 0.5
    print("       learns separable signal")


if __name__ == "__main__":
    test_learns_separable_signal()
    print("\n1/1 passed")
