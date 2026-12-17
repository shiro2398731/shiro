"""Reasoning baseline tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.reasoning_bench import run  # noqa: E402


def test_reasoning_baseline():
    r = run()
    assert r["pass"] == r["total"], r
    print("       reasoning baseline")


if __name__ == "__main__":
    test_reasoning_baseline()
    print("\n1/1 passed")
