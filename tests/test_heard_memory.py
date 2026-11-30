r"""听到记忆测试（2026-11-30）。"""

from __future__ import annotations

import os
import sys
import tempfile
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L3_memory.heard import HeardMemory, vectorize  # noqa: E402


def test_vector_is_stable_and_bounded():
    a = vectorize("在吗")
    b = vectorize("在吗")
    c = vectorize("再见")
    assert a == b and a != c
    assert len(a) == 16 and all(-1.0 <= x <= 1.0 for x in a)
    print("       stable 16-d vector")


def test_append_and_read_since():
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "heard.jsonl"
        m = HeardMemory(p)
        m.append("在吗", context={"uid": 1})
        recs, off = m.read_since(0)
        assert len(recs) == 1 and recs[0].text == "在吗"
        assert recs[0].context["uid"] == 1
        m.append("还在吗", context={"uid": 2})
        recs2, off2 = m.read_since(off)
        assert len(recs2) == 1 and recs2[0].text == "还在吗"
        assert off2 > off
        print("       append/read_since ok")


if __name__ == "__main__":
    test_vector_is_stable_and_bounded()
    test_append_and_read_since()
    print("\n2/2 passed")
