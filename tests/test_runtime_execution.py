"""Runtime execution-loop tests (2026-12-10)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.events import CognitiveEvent, EventSource  # noqa: E402
from src.L5_cognition.framework.executor import OperatorContext  # noqa: E402
from src.L5_cognition.framework.runtime import CognitiveRuntime  # noqa: E402
from src.L5_cognition.framework.state import InfoState  # noqa: E402
from src.L5_cognition.operators import OperatorClass, OperatorRecord  # noqa: E402


def rec(cls, op):
    return OperatorRecord(cls, op, "target", "none", "workspace", "online")


def test_gate_executes_in_tick():
    rt = CognitiveRuntime()
    a = InfoState(content="hello", handle="a")
    ev = CognitiveEvent(EventSource.PERCEPTION, priority=0.5,
                        event_id="e1", step=1,
                        payload={"record": rec(OperatorClass.GATE, "select"),
                                 "inputs": [a]})
    rt.submit(ev)
    rt.tick()
    assert rt.last_result is not None and rt.last_result.ok
    assert rt.trace[-1]["result"]["ok"] is True
    print("       tick executed gate")


def test_output_goes_to_exit_layer():
    rt = CognitiveRuntime()
    a = InfoState(content="hi", handle="a")
    ev = CognitiveEvent(EventSource.PERCEPTION, priority=0.5,
                        event_id="e2", step=1,
                        payload={"record": rec(OperatorClass.OUTPUT, "language"),
                                 "inputs": [a]})
    rt.submit(ev)
    rt.tick()
    assert len(rt.exit_layer.pending) == 1
    assert rt.exit_layer.pending[0].kind.value == "language"
    print("       output placed in ExitLayer")


def test_no_record_only_arbitrates():
    rt = CognitiveRuntime()
    rt.submit(CognitiveEvent(EventSource.INTERNAL_TIME, priority=0.2,
                            event_id="tick", step=1))
    rt.tick()
    assert rt.last_result is None
    assert rt.trace[-1]["result"] is None
    print("       no OperatorRecord => no execution")


def test_meta_event_outbox():
    rt = CognitiveRuntime()
    a = InfoState(content="x", handle="a")
    ev = CognitiveEvent(EventSource.CONFLICT_SIGNAL, priority=0.9,
                        event_id="c1", step=1,
                        payload={"record": rec(OperatorClass.META, "interrupt"),
                                 "inputs": [a],
                                 "context": OperatorContext(step=1)})
    rt.submit(ev)
    rt.tick()
    assert len(rt.outbox) == 1
    assert rt.outbox[0].source == EventSource.META_REQUEST
    print("       meta interrupt reached outbox")


if __name__ == "__main__":
    test_gate_executes_in_tick()
    test_output_goes_to_exit_layer()
    test_no_record_only_arbitrates()
    test_meta_event_outbox()
    print("\n4/4 passed")
