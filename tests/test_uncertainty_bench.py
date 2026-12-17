"""Uncertainty baseline tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.uncertainty_bench import run  # noqa: E402


def test_uncertainty_baseline():
    r = run()
    assert r["pass"] == r["total"], r
    print("       uncertainty confidence chain")


if __name__ == "__main__":
    test_uncertainty_baseline()
    print("\n1/1 passed")
