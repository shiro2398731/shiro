"""Held-out2 benchmark tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.nl_heldout2_bench import run  # noqa: E402


def test_heldout2_shape():
    r = run()
    assert r["llm_used"] is False
    assert r["total"] > 0
    print("       held-out2 benchmark shape")


if __name__ == "__main__":
    test_heldout2_shape()
    print("\n1/1 passed")
