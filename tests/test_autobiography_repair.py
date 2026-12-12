"""Autobiography repair tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.repair_autobiography import dedupe_rows  # noqa: E402


def test_dedupe_keeps_first_and_removes_duplicates():
    rows = [
        {"chapter": 1, "goals": 39, "recent_success": 10, "last": ["a"]},
        {"chapter": 2, "goals": 39, "recent_success": 10, "last": ["a"]},
        {"chapter": 3, "goals": 40, "recent_success": 10, "last": ["b"]},
    ]
    kept, removed = dedupe_rows(rows)
    assert [r["chapter"] for r in kept] == [1, 3]
    assert [r["chapter"] for r in removed] == [2]
    print("       autobiography dedupe keeps first")


if __name__ == "__main__":
    test_dedupe_keeps_first_and_removes_duplicates()
    print("\n1/1 passed")
