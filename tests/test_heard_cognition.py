r"""听到记忆进入认知的测试（2026-11-30）。"""

from __future__ import annotations

import os
import sys
import tempfile
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L3_memory.heard import HeardMemory  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402
from src.common.persist import build_l5_payload, apply_l5_payload  # noqa: E402


def _stream() -> Stream:
    st = Stream(dim=16)
    st.calibrate(np.zeros((1, 16)))
    return st


def test_no_file_is_noop():
    st = _stream()
    before = np.asarray(st._st.x).copy()
    n = st.poll_heard(path="data/experience/_missing.jsonl")
    assert n == 0 and np.allclose(np.asarray(st._st.x), before)
    print("       no file -> no change")


def test_new_heard_record_nudges_state_once():
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "heard.jsonl"
        HeardMemory(p).append("在吗", context={"uid": 1})
        st = _stream()
        st._heard_offset = 0
        before = np.asarray(st._st.x).copy()
        n = st.poll_heard(path=str(p))
        after = np.asarray(st._st.x).copy()
        assert n == 1 and st._heard_applied == 1
        assert len(st.thoughts.atoms) == 1
        assert st.thoughts.atoms[0].kind == "heard"
        assert np.all(np.isfinite(after))
        assert not np.allclose(before, after)
        # 再轮询一次不重复施加
        assert st.poll_heard(path=str(p)) == 0
        print("       heard once, state finite")


def test_heard_offset_roundtrips_in_l5():
    st = _stream()
    st._heard_offset = 123
    payload = build_l5_payload(st)
    st2 = _stream()
    apply_l5_payload(st2, payload)
    assert st2._heard_offset == 123
    print("       heard offset persisted")


if __name__ == "__main__":
    test_no_file_is_noop()
    test_new_heard_record_nudges_state_once()
    test_heard_offset_roundtrips_in_l5()
    print("\n3/3 passed")
