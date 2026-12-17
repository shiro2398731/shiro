"""OCNLI external benchmark shape test (local data required)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.ocnli_eval import run  # noqa: E402


def test_ocnli_baseline_shape():
    r = run(5)
    assert r["total"] == 5
    assert 0 <= r["pass"] <= 5
    print(f"       OCNLI baseline shape ({r['pass']}/{r['total']})")


if __name__ == "__main__":
    test_ocnli_baseline_shape()
    print("\n1/1 passed")
