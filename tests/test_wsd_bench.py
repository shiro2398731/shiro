"""Word-sense disambiguation tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.wsd_bench import run  # noqa: E402


def test_wsd_heldout3():
    r = run()
    assert r["total"] == 8
    assert r["pass"] == 7, r
    print("       COW context WSD held-out3 (known measure-word gap)")


if __name__ == "__main__":
    test_wsd_heldout3()
    print("\n1/1 passed")
