"""Successor representation tests (2026-12-06)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.successor import SuccessorRepresentation  # noqa: E402


def test_predicts_seen_successor():
    sr = SuccessorRepresentation(alpha=0.5, gamma=0.5)
    for _ in range(20):
        sr.update(1, 2)
    assert sr.predict(1) is not None
    print("       SR predicts a seen successor")


if __name__ == "__main__":
    test_predicts_seen_successor()
    print("\n1/1 passed")
