"""Unified operator executor tests (2026-12-10)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.executor import (  # noqa: E402
    EpisodicStore, OperatorContext, OperatorError, OperatorExecutor,
)
from src.L5_cognition.operators import OperatorClass, OperatorRecord  # noqa: E402
from src.L5_cognition.framework.state import (  # noqa: E402
    Destination, InfoState, Structure,
)


def rec(op_class, operation, target="x"):
    return OperatorRecord(op_class, operation, target, "none",
                          "workspace", "online")


def test_nine_classes_dispatch():
    ex = OperatorExecutor()
    a = InfoState(content="Hello", handle="a", salience=0.8)
    b = InfoState(content="World", handle="b", salience=0.3)
    cases = [
        (OperatorClass.GATE, "select", [a, b]),
        (OperatorClass.MAINTAIN, "refresh", [a]),
        (OperatorClass.TRANSFORM, "recode", [a]),
        (OperatorClass.ASSOCIATE, "match", [a, b]),
        (OperatorClass.ASSIGN, "confidence", [a]),
        (OperatorClass.GENERATE, "hypothesis", [a]),
        (OperatorClass.CONSOLIDATE, "encode", [a]),
        (OperatorClass.OUTPUT, "language", [a]),
        (OperatorClass.META, "monitor", [a]),
    ]
    for cls, op, rows in cases:
        result = ex.execute(rec(cls, op), rows)
        assert result.ok, (cls, op, result.error)
    assert len({c[0] for c in cases}) == 9
    print("       nine classes dispatched")


def test_rejects_mental_action_strings():
    ex = OperatorExecutor()
    try:
        ex.execute("ATTEND", [InfoState(content=1, handle="a")])
    except TypeError:
        print("       old MentalAction strings rejected")
        return
    raise AssertionError("string was accepted")


def test_memory_roundtrip():
    ex = OperatorExecutor()
    a = InfoState(content="remember me", handle="a", confidence=0.8)
    encoded = ex.execute(rec(OperatorClass.CONSOLIDATE, "encode"), [a])
    assert encoded.ok and encoded.state.handle
    got = ex.execute(rec(OperatorClass.CONSOLIDATE, "retrieve"),
                     [encoded.state])
    assert got.ok and got.state.content == "remember me"
    print("       episodic encode/retrieve roundtrip")


def test_output_is_structured_only():
    ex = OperatorExecutor()
    a = InfoState(content="hello", handle="a")
    result = ex.execute(rec(OperatorClass.OUTPUT, "language"), [a])
    assert result.exit_request is not None
    assert result.exit_request.to_dict()["kind"] == "language"
    print("       output is ExitRequest, not LLM text")


def test_unsupported_operation_fails_explicitly():
    ex = OperatorExecutor()
    result = ex.execute(rec(OperatorClass.TRANSFORM, "teleport"),
                        [InfoState(content="x", handle="a")])
    assert not result.ok and result.error
    print("       unsupported operation fails explicitly")


if __name__ == "__main__":
    test_nine_classes_dispatch()
    test_rejects_mental_action_strings()
    test_memory_roundtrip()
    test_output_is_structured_only()
    test_unsupported_operation_fails_explicitly()
    print("\n5/5 passed")
