"""Six-layer framework contract tests (2026-12-10)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework import (  # noqa: E402
    CognitiveEvent, CognitiveRuntime, Destination, EventSource, ExitKind,
    ExitRequest, InfoState, Structure, TimePosition, compose,
)
from src.L5_cognition.operators import (  # noqa: E402
    OperatorClass, OperatorRecord, recall_plan,
)


def test_six_event_sources_route():
    rt = CognitiveRuntime()
    for i, source in enumerate(EventSource):
        rt.submit(CognitiveEvent(source=source, priority=0.1 * i,
                                 event_id=f"e{i}", step=0))
    seen = []
    while True:
        arb = rt.tick()
        if arb is None:
            break
        seen.append(arb.event.source)
    assert set(seen) == set(EventSource)
    print("       six event sources routed:", len(seen))


def test_scheduler_arbitrates_highest_priority():
    from src.L5_cognition.framework import Scheduler
    s = Scheduler()
    s.submit(CognitiveEvent(EventSource.PERCEPTION, priority=0.2,
                            event_id="low", step=1))
    s.submit(CognitiveEvent(EventSource.CONFLICT_SIGNAL, priority=0.9,
                            event_id="high", step=2))
    a = s.arbitrate()
    assert a is not None and a.event.event_id == "high"
    assert s.pending_count() == 1
    print("       arbitration picked:", a.event.event_id, a.operator)


def test_meta_observes_and_interrupts():
    rt = CognitiveRuntime()
    rt.submit(CognitiveEvent(EventSource.INTERNAL_TIME, priority=0.4,
                            event_id="tick", step=1))
    rt.tick()
    assert rt.meta.metrics()["observations"] == 1
    ev = rt.meta.request_interrupt("conflict", step=2)
    assert ev.source == EventSource.META_REQUEST
    print("       meta observed and can interrupt")


def test_exit_is_structured_only():
    rt = CognitiveRuntime()
    req = ExitRequest(ExitKind.LANGUAGE, {"text": "..."}, step=1)
    rt.exit_layer.submit(req)
    rows = rt.exit_layer.drain()
    assert len(rows) == 1 and rows[0].kind == ExitKind.LANGUAGE
    assert not rt.exit_layer.pending
    print("       exit is structured, renderer external")


def test_state_has_required_factors():
    st = InfoState(content={"x": 1}, handle="h1", confidence=0.7,
                   valence=-0.2, salience=0.9, provenance="heard",
                   destination=Destination.WORKSPACE,
                   structure=Structure.CAUSAL,
                   time_position=TimePosition.ONLINE)
    row = st.to_dict()
    for key in ("handle", "confidence", "valence", "salience",
                "provenance", "destination", "structure", "time_position"):
        assert key in row
    print("       InfoState factors present")


def test_composition_is_factor_combination():
    steps = recall_plan()
    comp = compose("recall-example", steps)
    assert comp.classes() == [r.op_class.name.lower() for r in steps]
    assert "consolidate" in comp.classes()
    print("       composition classes:", comp.classes())


if __name__ == "__main__":
    test_six_event_sources_route()
    test_scheduler_arbitrates_highest_priority()
    test_meta_observes_and_interrupts()
    test_exit_is_structured_only()
    test_state_has_required_factors()
    test_composition_is_factor_combination()
    print("\n6/6 passed")
