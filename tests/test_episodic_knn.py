"""EpisodicKNN tests (2026-12-06)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.episodic_knn import EpisodicKNN  # noqa: E402


def test_exact_context_wins():
    knn = EpisodicKNN(k=3, window=10)
    for _ in range(3):
        knn.update(1, 2, 3)
    for _ in range(1):
        knn.update(9, 2, 4)
    assert knn.predict(1, 2) == 3
    print("       exact-context kNN vote")


if __name__ == "__main__":
    test_exact_context_wins()
    print("\n1/1 passed")
