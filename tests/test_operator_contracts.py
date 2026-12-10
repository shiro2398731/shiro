"""Operator transition-contract tests (2026-12-10)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.contracts import (  # noqa: E402
    ContractViolation, default_registry,
)
from src.L5_cognition.framework.executor import OperatorExecutor  # noqa: E402
from src.L5_cognition.framework.state import InfoState  # noqa: E402
from src.L5_cognition.operators import OperatorClass, OperatorRecord  # noqa: E402


def rec(cls, op):
    return OperatorRecord(cls, op, "target", "none", "workspace", "online")


def test_all_nine_classes_have_contracts():
    reg = default_registry()
    assert len(reg.classes()) == 9
    print("       contracts for nine classes")


def test_strict_executor_rejects_bad_precondition():
    ex = OperatorExecutor(strict_contracts=True)
    try:
        ex.execute(rec(OperatorClass.GATE, "select"), [])
    except ValueError:
        print("       empty input rejected before contract")
        return
    raise AssertionError("bad precondition accepted")


def test_strict_executor_passes_valid_contract():
    ex = OperatorExecutor(strict_contracts=True)
    result = ex.execute(rec(OperatorClass.ASSIGN, "confidence"),
                        [InfoState(content="x", handle="a")])
    assert result.ok
    assert 0.0 <= result.state.confidence <= 1.0
    print("       strict contract passed:", result.state.confidence)


def test_contract_metadata():
    reg = default_registry()
    a = reg.get(rec(OperatorClass.ASSIGN, "confidence"))
    b = reg.get(rec(OperatorClass.CONSOLIDATE, "encode"))
    assert a is not None and a.idempotent
    assert b is not None and not b.idempotent
    print("       idempotence metadata:", a.idempotent, b.idempotent)


if __name__ == "__main__":
    test_all_nine_classes_have_contracts()
    test_strict_executor_rejects_bad_precondition()
    test_strict_executor_passes_valid_contract()
    test_contract_metadata()
    print("\n4/4 passed")
