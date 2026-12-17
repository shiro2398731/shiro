"""Held-out4 WSD tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.wsd_heldout4 import run  # noqa: E402


def test_wsd_heldout4():
    r = run()
    assert r["pass"] == r["total"], r
    print("       WSD held-out4")


if __name__ == "__main__":
    test_wsd_heldout4()
    print("\n1/1 passed")
