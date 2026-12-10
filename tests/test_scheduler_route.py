"""Scheduler/executor interface tests (2026-12-10)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.events import CognitiveEvent, EventSource  # noqa: E402
from src.L5_cognition.framework.scheduler import Scheduler  # noqa: E402
from src.L5_cognition.operators import OperatorClass, OperatorRecord  # noqa: E402


def rec(cls, op):
    return OperatorRecord(cls, op, "target", "none", "workspace", "online")


def test_payload_operator_wins_over_route():
    s = Scheduler()
    ev = CognitiveEvent(
        EventSource.PERCEPTION, priority=0.5, event_id="e1", step=1,
        payload={"record": rec(OperatorClass.TRANSFORM, "recode"),
                 "inputs": []})
    s.submit(ev)
    arb = s.arbitrate()
    assert arb is not None
    assert arb.route == "gate"
    assert arb.operator == "transform"
    assert arb.executable is True
    assert arb.reason == "payload_operator"
    print("       route=gate, actual operator=transform")


def test_no_record_route_is_not_operator():
    s = Scheduler()
    s.submit(CognitiveEvent(EventSource.INTERNAL_TIME, priority=0.2,
                            event_id="t", step=1))
    arb = s.arbitrate()
    assert arb is not None
    assert arb.route == "maintain"
    assert arb.operator is None
    assert arb.executable is False
    assert arb.reason == "no_payload_record"
    print("       no record: route is advisory, not operator")


if __name__ == "__main__":
    test_payload_operator_wins_over_route()
    test_no_record_route_is_not_operator()
    print("\n2/2 passed")
