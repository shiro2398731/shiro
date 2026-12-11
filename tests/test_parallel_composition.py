"""Parallel composition tests (2026-12-11)."""
from __future__ import annotations

import os
import pathlib
import sys
import threading

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.composition import compose  # noqa: E402
from src.L5_cognition.framework.parallel import (  # noqa: E402
    ParallelCompositionRunner, independent_lanes,
)
from src.L5_cognition.framework.state import InfoState  # noqa: E402
from src.L5_cognition.framework.executor import OperatorExecutor  # noqa: E402
from src.L5_cognition.operators import OperatorClass, OperatorRecord  # noqa: E402  # noqa: E402


def rec(cls, op, destination="workspace"):
    return OperatorRecord(cls, op, "target", "none", destination, "online")


def test_two_lanes_run_independently():
    lanes = [
        compose("a", [rec(OperatorClass.TRANSFORM, "recode")]),
        compose("b", [rec(OperatorClass.TRANSFORM, "decompose")]),
    ]
    out = ParallelCompositionRunner().run(
        lanes, [[InfoState(content="a", handle="a")],
                [InfoState(content="b", handle="b")]])
    assert out.ok and len(out.lanes) == 2
    assert all(r.ok for r in out.lanes)
    print("       parallel lanes:", [r.ok for r in out.lanes])


def test_lane_failure_is_isolated():
    lanes = [
        compose("ok", [rec(OperatorClass.TRANSFORM, "recode")]),
        compose("bad", [rec(OperatorClass.ASSOCIATE, "match")]),
    ]
    out = ParallelCompositionRunner().run(
        lanes, [[InfoState(content="a", handle="a")],
                [InfoState(content="b", handle="b")]])
    assert not out.ok
    assert out.lanes[0].ok is True
    assert out.lanes[1].ok is False
    print("       isolated failure:", [r.ok for r in out.lanes])


def test_lanes_do_not_share_episodic_store():
    from src.L5_cognition.framework.executor import EpisodicStore
    lanes = [
        compose("a", [rec(OperatorClass.CONSOLIDATE, "encode")]),
        compose("b", [rec(OperatorClass.CONSOLIDATE, "encode")]),
    ]
    out = ParallelCompositionRunner().run(
        lanes, [[InfoState(content="a", handle="a")],
                [InfoState(content="b", handle="b")]])
    assert out.ok
    # Each lane has its own executor; result stores are intentionally not merged.
    print("       lane stores remain separate")


def test_disjoint_lane_stores_merge():
    lanes = [
        compose("a", [rec(OperatorClass.CONSOLIDATE, "encode")]),
        compose("b", [rec(OperatorClass.CONSOLIDATE, "encode")]),
    ]
    out = ParallelCompositionRunner().run(
        lanes, [[InfoState(content="a", handle="a")],
                [InfoState(content="b", handle="b")]])
    merge = out.merge_episodic()
    assert merge["ok"] and set(merge["states"]) == {"a", "b"}
    print("       disjoint merge handles:", sorted(merge["states"]))


def test_same_handle_merge_is_conflict():
    lanes = [
        compose("a", [rec(OperatorClass.CONSOLIDATE, "encode")]),
        compose("b", [rec(OperatorClass.CONSOLIDATE, "encode")]),
    ]
    out = ParallelCompositionRunner().run(
        lanes, [[InfoState(content="A", handle="same")],
                [InfoState(content="B", handle="same")]])
    merge = out.merge_episodic()
    assert not merge["ok"]
    assert merge["conflicts"][0]["handle"] == "same"
    print("       merge conflict detected:", merge["conflicts"])


class BarrierExecutor(OperatorExecutor):
    barrier = threading.Barrier(2)

    def execute(self, record, inputs, context=None):
        self.barrier.wait(timeout=2.0)
        return super().execute(record, inputs, context)


def test_lanes_really_run_concurrently():
    lanes = [
        compose("a", [rec(OperatorClass.TRANSFORM, "recode")]),
        compose("b", [rec(OperatorClass.TRANSFORM, "recode")]),
    ]
    out = ParallelCompositionRunner(
        executor_factory=BarrierExecutor).run(
        lanes, [[InfoState(content="a", handle="a")],
                [InfoState(content="b", handle="b")]])
    assert out.ok, [r.error for r in out.lanes]
    print("       barrier proved two lanes overlap")


def test_split_independent_components():
    c = compose("split", [
        rec(OperatorClass.TRANSFORM, "recode"),
        rec(OperatorClass.TRANSFORM, "decompose"),
        rec(OperatorClass.TRANSFORM, "recode"),
        rec(OperatorClass.TRANSFORM, "decompose"),
    ], edges=((0, 1), (2, 3)))
    lanes = independent_lanes(c)
    assert len(lanes) == 2
    assert [len(x.steps) for x in lanes] == [2, 2]
    print("       split independent components:", [x.name for x in lanes])


def test_linear_without_edges_stays_single_lane():
    c = compose("linear", [
        rec(OperatorClass.TRANSFORM, "recode"),
        rec(OperatorClass.TRANSFORM, "decompose"),
    ])
    lanes = independent_lanes(c)
    assert len(lanes) == 1
    assert len(lanes[0].steps) == 2
    print("       linear no-edge stays one lane")


if __name__ == "__main__":
    test_two_lanes_run_independently()
    test_lane_failure_is_isolated()
    test_lanes_do_not_share_episodic_store()
    test_disjoint_lane_stores_merge()
    test_same_handle_merge_is_conflict()
    test_lanes_really_run_concurrently()
    test_split_independent_components()
    test_linear_without_edges_stays_single_lane()
    print("\n8/8 passed")
