"""Frozen NLU evaluation test (records the score, does not tune it)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.frozen_eval import run  # noqa: E402


def test_frozen_eval_shape():
    r = run()
    assert r["total"] >= 60
    assert r["pass"] <= r["total"]
    r["rows"].sort(key=lambda x: x["id"])
    print(f"       frozen NLU: {r['pass']}/{r['total']}")


if __name__ == "__main__":
    test_frozen_eval_shape()
    print("\n1/1 passed")
