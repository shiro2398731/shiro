"""Target-selection boundary tests (2026-12-10)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.executor import (  # noqa: E402
    OperatorError, OperatorExecutor,
)
from src.L5_cognition.framework.state import InfoState  # noqa: E402
from src.L5_cognition.operators import OperatorClass, OperatorRecord  # noqa: E402


def rec(cls, op, target="target"):
    return OperatorRecord(cls, op, target, "none", "workspace", "online")


def test_gate_target_selects_handle():
    ex = OperatorExecutor()
    a = InfoState(content="a", handle="a", salience=0.9)
    b = InfoState(content="b", handle="b", salience=0.1)
    result = ex.execute(rec(OperatorClass.GATE, "select", target="b"), [a, b])
    assert result.ok and result.state.handle == "b"
    print("       gate target selected b")


def test_retrieve_target_uses_handle():
    ex = OperatorExecutor()
    a = InfoState(content="remember", handle="a")
    ex.execute(rec(OperatorClass.CONSOLIDATE, "encode"), [a])
    got = ex.execute(rec(OperatorClass.CONSOLIDATE, "retrieve", target="a"),
                     [InfoState(content="query", handle="q")])
    assert got.ok and got.state.content == "remember"
    print("       retrieve target used a")


def test_unknown_target_fails():
    ex = OperatorExecutor()
    try:
        ex.execute(rec(OperatorClass.GATE, "select", target="missing"),
                   [InfoState(content="a", handle="a")])
    except OperatorError:
        print("       unknown target rejected")
        return
    raise AssertionError("unknown target accepted")


def test_unsupported_target_operator_rejected():
    ex = OperatorExecutor()
    try:
        ex.execute(rec(OperatorClass.TRANSFORM, "recode", target="a"),
                   [InfoState(content="a", handle="a")])
    except OperatorError:
        print("       non-declared target operator rejected")
        return
    raise AssertionError("non-declared target accepted")


if __name__ == "__main__":
    test_gate_target_selects_handle()
    test_retrieve_target_uses_handle()
    test_unknown_target_fails()
    test_unsupported_target_operator_rejected()
    print("\n4/4 passed")
