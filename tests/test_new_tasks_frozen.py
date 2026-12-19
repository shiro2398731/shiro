"""Frozen new-task dataset integrity tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.clue_classify import read  # noqa: E402
from tools.c3_baseline import questions  # noqa: E402


def test_new_task_freeze():
    assert len(read("tnews", "dev", 100)) == 100
    assert len(read("iflytek", "dev", 100)) == 100
    qs = questions(100)
    assert len(qs) == 100
    assert all(q["answer"] in q["choices"] for q in qs)
    print("       TNEWS / IFLYTEK / C3 frozen100")


if __name__ == "__main__":
    test_new_task_freeze()
    print("\n1/1 passed")
