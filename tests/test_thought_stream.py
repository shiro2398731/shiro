r"""思想流测试（2026-11-29）。"""

from __future__ import annotations

import os
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.thought import ThoughtStream  # noqa: E402


def test_ingest_is_stable_and_counts():
    ts = ThoughtStream()
    a = ts.ingest("notice", [32435], 1, 0.5)
    b = ts.ingest("notice", [32435], 2, 0.7)
    assert a.symbol == b.symbol == "notice:32435"
    assert b.count == 2 and b.last_step == 2
    print("       same relation -> one atom, count=2")


def test_selection_needs_history_and_threshold():
    ts = ThoughtStream()
    for i in range(10):
        ts.ingest("notice", [i], i, float(i))
    # 最新/最高的是 9，但刚进 history 的分布要够；9 在 0.9 分位
    chosen = ts.select(min_history=8, threshold=0.9)
    assert chosen is not None and chosen.content == (9,)
    print("       selected", chosen.symbol)


def test_expression_is_once_per_symbol():
    ts = ThoughtStream()
    a = ts.ingest("move", [1, 2], 1, 1.0)
    assert ts.mark_expressed(a) is True
    assert ts.mark_expressed(a) is False
    print("       expressed once")


def test_expressed_thought_yields_to_next():
    ts = ThoughtStream()
    for i in range(10):
        ts.ingest("notice", [i], i, float(i))
    first = ts.select()
    assert first is not None and first.content == (9,)
    ts.mark_expressed(first)
    second = ts.select()
    assert second is not None and second.content == (8,), second
    print(f"       {first.symbol} -> {second.symbol}")


def test_sparse_heard_is_eligible_after_one_history():
    ts = ThoughtStream()
    for i in range(10):
        ts.ingest("move", [i, i + 1], i, 1.0)
    a = ts.select()
    assert a is not None
    ts.mark_expressed(a)
    h = ts.ingest("heard", [42], 20, 1.0)
    b = ts.select()
    assert b is not None and b.symbol == h.symbol, b
    print("       sparse heard ->", b.symbol)


def test_persistence_roundtrip():
    ts = ThoughtStream()
    ts.ingest("surprise", [3, 4], 5, 1.0)
    ts.mark_expressed(ts.atoms[0])
    ts2 = ThoughtStream.from_dict(ts.to_dict())
    assert ts2.to_dict() == ts.to_dict()
    print("       roundtrip ok")


if __name__ == "__main__":
    for fn in (test_ingest_is_stable_and_counts,
               test_selection_needs_history_and_threshold,
               test_expression_is_once_per_symbol,
               test_expressed_thought_yields_to_next,
               test_sparse_heard_is_eligible_after_one_history,
               test_persistence_roundtrip):
        fn()
    print("\n6/6 passed")
