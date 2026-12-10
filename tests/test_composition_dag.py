"""Composition DAG / partial-commit tests (2026-12-10)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.composition import (  # noqa: E402
    CompositionError, CompositionResult, CompositionRunner, compose,
)
from src.L5_cognition.framework.executor import OperatorExecutor  # noqa: E402
from src.L5_cognition.framework.state import InfoState  # noqa: E402
from src.L5_cognition.operators import OperatorClass, OperatorRecord  # noqa: E402


def rec(cls, op, destination="workspace"):
    return OperatorRecord(cls, op, "target", "none", destination, "online")


def test_dag_success():
    c = compose("dag", [
        rec(OperatorClass.TRANSFORM, "recode"),
        rec(OperatorClass.TRANSFORM, "decompose"),
        rec(OperatorClass.OUTPUT, "language"),
    ], edges=((0, 1), (1, 2)))
    result = CompositionRunner().run(c, [InfoState(content="a", handle="a")])
    assert result.ok and result.executed_order == [0, 1, 2]
    print("       DAG executed:", result.executed_order)


def test_cycle_rejected():
    c = compose("cycle", [
        rec(OperatorClass.TRANSFORM, "recode"),
        rec(OperatorClass.TRANSFORM, "recode"),
    ], edges=((0, 1), (1, 0)))
    try:
        CompositionRunner().run(c, [InfoState(content="a", handle="a")])
    except CompositionError:
        print("       cycle rejected")
        return
    raise AssertionError("cycle accepted")


def test_dependency_failure_skips_dependents():
    c = compose("dep-fail", [
        rec(OperatorClass.ASSOCIATE, "match"),
        rec(OperatorClass.OUTPUT, "language"),
    ], edges=((0, 1),))
    result = CompositionRunner().run(c, [InfoState(content="a", handle="a")])
    assert not result.ok
    assert result.executed_order == []
    assert result.skipped == [1]
    print("       dependency failure skipped:", result.skipped)


def test_partial_commit_keeps_prior_work():
    ex = OperatorExecutor()
    c = compose("partial", [
        rec(OperatorClass.CONSOLIDATE, "encode"),
        rec(OperatorClass.GATE, "select", destination="long_term"),
    ])
    result = CompositionRunner(ex).run(
        c, [InfoState(content="a", handle="a")], partial_commit=True)
    assert not result.ok
    assert result.rolled_back is False
    assert len(ex.store) == 1
    print("       partial commit kept store:", len(ex.store))


def test_partial_commit_and_rollback_are_exclusive():
    try:
        CompositionResult(ok=False, completed=0, failed_step=0, error="x",
                          rolled_back=True, partial_commit=True)
    except CompositionError:
        print("       partial_commit/rolled_back mutual exclusion")
        return
    raise AssertionError("both flags accepted")


def test_toposort_is_deterministic():
    c = compose("order", [
        rec(OperatorClass.TRANSFORM, "recode"),
        rec(OperatorClass.TRANSFORM, "decompose"),
        rec(OperatorClass.ASSOCIATE, "match"),
        rec(OperatorClass.OUTPUT, "language"),
    ], edges=((0, 2), (1, 2), (2, 3)))
    first = CompositionRunner().run(
        c, [InfoState(content="a", handle="a")]).executed_order
    second = CompositionRunner().run(
        c, [InfoState(content="a", handle="a")]).executed_order
    assert first == second == [0, 1, 2, 3]
    print("       deterministic topo order:", first)


if __name__ == "__main__":
    test_dag_success()
    test_cycle_rejected()
    test_dependency_failure_skips_dependents()
    test_partial_commit_keeps_prior_work()
    test_partial_commit_and_rollback_are_exclusive()
    test_toposort_is_deterministic()
    print("\n6/6 passed")
