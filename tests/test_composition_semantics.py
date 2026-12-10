"""Composition semantics tests (2026-12-10)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.composition import (  # noqa: E402
    CompositionRunner, compose,
)
from src.L5_cognition.framework.executor import OperatorExecutor  # noqa: E402
from src.L5_cognition.framework.state import InfoState  # noqa: E402
from src.L5_cognition.operators import OperatorClass, OperatorRecord  # noqa: E402


def rec(cls, op, destination="workspace"):
    return OperatorRecord(cls, op, "target", "none", destination, "online")


def test_successful_linear_chain():
    ex = OperatorExecutor()
    c = compose("hello", [
        rec(OperatorClass.TRANSFORM, "recode"),
        rec(OperatorClass.OUTPUT, "language"),
    ])
    result = CompositionRunner(ex).run(c, [InfoState(content="hello", handle="a")])
    assert result.ok
    assert result.completed == 2
    assert len(result.exit_requests) == 1
    print("       composition success: 2 steps, 1 exit request")


def test_failure_stops_partial_success():
    c = compose("bad", [
        rec(OperatorClass.GATE, "select"),
        rec(OperatorClass.ASSOCIATE, "match"),
    ])
    result = CompositionRunner().run(c, [InfoState(content="a", handle="a")])
    assert not result.ok
    assert result.completed == 1
    assert result.failed_step == 1
    print("       failure stopped at step", result.failed_step,
          "completed", result.completed)


def test_rollback_restores_episodic_store():
    ex = OperatorExecutor()
    c = compose("rollback", [
        rec(OperatorClass.CONSOLIDATE, "encode"),
        rec(OperatorClass.GATE, "select", destination="long_term"),
    ])
    before = len(ex.store)
    result = CompositionRunner(ex).run(c, [InfoState(content="a", handle="a")])
    assert not result.ok
    assert result.rolled_back
    assert len(ex.store) == before
    print("       rollback restored store size:", before)


def test_unsupported_step_propagates():
    c = compose("unsupported", [
        rec(OperatorClass.TRANSFORM, "teleport"),
    ])
    result = CompositionRunner().run(c, [InfoState(content="a", handle="a")])
    assert not result.ok and result.failed_step == 0
    print("       unsupported step propagated")


def test_first_step_failure_semantics():
    c = compose("first-fail", [
        rec(OperatorClass.ASSOCIATE, "match"),
    ])
    result = CompositionRunner().run(c, [InfoState(content="a", handle="a")])
    assert not result.ok
    assert result.completed == 0
    assert result.failed_step == 0
    assert result.results == []
    assert result.exit_requests == []
    assert result.rolled_back is True
    print("       first-step failure: completed=0, empty results/exits")


def test_rollback_clears_uncommitted_exits():
    ex = OperatorExecutor()
    c = compose("exit-then-fail", [
        rec(OperatorClass.OUTPUT, "language"),
        rec(OperatorClass.GATE, "select", destination="long_term"),
    ])
    result = CompositionRunner(ex).run(c, [InfoState(content="a", handle="a")])
    assert not result.ok
    assert result.rolled_back is True
    assert result.exit_requests == []
    print("       rollback discarded uncommitted ExitRequest")


def test_state_store_rollback():
    from src.L5_cognition.framework.representation import Owner, StateStore
    from src.L5_cognition.framework.state import RepresentationKind
    store = StateStore()
    st = InfoState(content="x", handle="a", kind=RepresentationKind.ATOM)
    store.register(st, Owner.WORKSPACE)
    before = store.snapshot()
    c = compose("state-rollback", [
        rec(OperatorClass.CONSOLIDATE, "encode"),
        rec(OperatorClass.GATE, "select", destination="long_term"),
    ])
    result = CompositionRunner(state_store=store).run(
        c, [InfoState(content="a", handle="a")])
    assert not result.ok and result.rolled_back
    assert store.snapshot().keys() == before.keys()
    print("       StateStore workspace restored")


if __name__ == "__main__":
    test_successful_linear_chain()
    test_failure_stops_partial_success()
    test_rollback_restores_episodic_store()
    test_unsupported_step_propagates()
    test_first_step_failure_semantics()
    test_rollback_clears_uncommitted_exits()
    test_state_store_rollback()
    print("\n7/7 passed")
