"""Five-tuple consumption tests (2026-12-10)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.contracts import ContractViolation  # noqa: E402
from src.L5_cognition.framework.executor import OperatorExecutor  # noqa: E402
from src.L5_cognition.framework.state import (  # noqa: E402
    Destination, InfoState, Structure, TimePosition,
)
from src.L5_cognition.operators import OperatorClass, OperatorRecord  # noqa: E402


def rec(cls, op, structure="none", destination="workspace",
        time_position="online"):
    return OperatorRecord(cls, op, "target", structure,
                          destination, time_position)


def test_structure_and_time_are_consumed():
    ex = OperatorExecutor()
    state = InfoState(content="x", handle="a")
    result = ex.execute(
        rec(OperatorClass.TRANSFORM, "recode",
            structure="causal", time_position="retrospective"), [state])
    assert result.ok
    assert result.state.structure == Structure.CAUSAL
    assert result.state.time_position == TimePosition.RETROSPECTIVE
    print("       structure/time_position consumed")


def test_explicit_destination_must_match_contract():
    ex = OperatorExecutor()
    state = InfoState(content="x", handle="a")
    try:
        ex.execute(rec(OperatorClass.GATE, "select",
                       destination="long_term"), [state])
    except ContractViolation:
        print("       wrong explicit destination rejected")
        return
    raise AssertionError("wrong destination accepted")


def test_default_workspace_does_not_override_language():
    ex = OperatorExecutor()
    state = InfoState(content="x", handle="a")
    result = ex.execute(rec(OperatorClass.OUTPUT, "language"), [state])
    assert result.ok
    assert result.state.destination == Destination.LANGUAGE
    assert result.exit_request is not None
    print("       language destination preserved under workspace wildcard")


def test_meta_monitor_destination():
    ex = OperatorExecutor()
    state = InfoState(content="x", handle="a")
    result = ex.execute(rec(OperatorClass.META, "monitor"), [state])
    assert result.ok
    assert result.state.destination == Destination.META
    print("       meta monitor produces meta destination")


if __name__ == "__main__":
    test_structure_and_time_are_consumed()
    test_explicit_destination_must_match_contract()
    test_default_workspace_does_not_override_language()
    test_meta_monitor_destination()
    print("\n4/4 passed")
