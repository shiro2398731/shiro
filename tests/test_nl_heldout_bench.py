"""Held-out benchmark tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.nl_heldout_bench import run  # noqa: E402


def test_heldout_shape():
    r = run()
    assert r["llm_used"] is False
    assert r["total"] > 0
    print("       held-out benchmark shape")


if __name__ == "__main__":
    test_heldout_shape()
    print("\n1/1 passed")
