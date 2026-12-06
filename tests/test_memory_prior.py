"""MemoryPrior tests (2026-12-06)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L3_memory.recall import Recall  # noqa: E402
from src.L5_cognition.memory_prior import MemoryPrior  # noqa: E402


def test_update_top_and_decay():
    mp = MemoryPrior(decay=0.5, floor=0.1)
    mp.update(Recall(path=[10, 20, 30], weights=[1.0, 0.8, 0.4]))
    assert mp.peak() == 20
    mp.step()
    assert abs(mp.weights[20] - 0.4) < 1e-9
    mp.step()
    assert abs(mp.weights[20] - 0.2) < 1e-9
    mp.step()
    assert mp.peak() is None
    print("       update/top/decay")


if __name__ == "__main__":
    test_update_top_and_decay()
    print("\n1/1 passed")
