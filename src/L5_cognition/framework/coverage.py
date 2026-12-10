"""Executable coverage audit and counterexample set (2026-12-10).

This reports what the framework can actually exercise. It does not certify
operation/event/scheduling closure; missing coverage is explicit.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .contracts import ContractViolation, default_registry
from .events import EVENT_TO_OPERATOR, CognitiveEvent, EventSource
from .executor import OperatorExecutor
from .representation import validate
from .scheduler import Scheduler
from .state import InfoState, RepresentationKind
from src.L5_cognition.operators import OperatorClass, OperatorRecord


@dataclass(frozen=True)
class CounterexampleResult:
    name: str
    passed: bool
    detail: str

    def to_dict(self) -> dict:
        return {"name": self.name, "passed": self.passed,
                "detail": self.detail}


@dataclass
class CoverageReport:
    covered_classes: list[str] = field(default_factory=list)
    missing_classes: list[str] = field(default_factory=list)
    event_sources: list[str] = field(default_factory=list)
    route_ok: bool = False
    operator_ok: bool = False
    counterexamples: list[CounterexampleResult] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return (not self.missing_classes and self.route_ok
                and self.operator_ok
                and all(c.passed for c in self.counterexamples))

    def to_dict(self) -> dict:
        return {
            "passed": self.passed,
            "covered_classes": self.covered_classes,
            "missing_classes": self.missing_classes,
            "event_sources": self.event_sources,
            "route_ok": self.route_ok,
            "operator_ok": self.operator_ok,
            "counterexamples": [c.to_dict() for c in self.counterexamples],
        }


def _rec(cls, op, destination="workspace"):
    return OperatorRecord(cls, op, "target", "none", destination, "online")


def _case_missing_input() -> bool:
    try:
        OperatorExecutor().execute(_rec(OperatorClass.GATE, "select"), [])
    except ValueError:
        return True
    return False


def _case_bad_atom() -> bool:
    st = InfoState(content="x", handle="a", kind=RepresentationKind.ATOM,
                   refs=("b",))
    return bool(validate(st))


def _case_unsupported_operation() -> bool:
    result = OperatorExecutor().execute(
        _rec(OperatorClass.TRANSFORM, "teleport"),
        [InfoState(content="x", handle="a")])
    return (not result.ok) and bool(result.error)


def _case_bad_destination() -> bool:
    try:
        OperatorExecutor().execute(
            _rec(OperatorClass.GATE, "select", destination="long_term"),
            [InfoState(content="x", handle="a")])
    except ContractViolation:
        return True
    return False


def _case_no_record_no_execution() -> bool:
    from .runtime import CognitiveRuntime
    rt = CognitiveRuntime()
    rt.submit(CognitiveEvent(EventSource.INTERNAL_TIME, priority=0.2,
                            event_id="audit", step=1))
    rt.tick()
    return rt.last_result is None


def run_audit() -> CoverageReport:
    registry = default_registry()
    covered = [c.name.lower() for c in registry.classes()]
    missing = [c.name.lower() for c in OperatorClass
               if c.name.lower() not in covered]

    scheduler = Scheduler()
    scheduler.submit(CognitiveEvent(
        EventSource.PERCEPTION, priority=0.5, event_id="audit-route", step=1,
        payload={"record": _rec(OperatorClass.TRANSFORM, "recode"),
                 "inputs": []}))
    arb = scheduler.arbitrate()
    route_ok = bool(arb and arb.route == "gate")
    operator_ok = bool(arb and arb.operator == "transform")

    cases = [
        ("missing_input", _case_missing_input),
        ("bad_atom", _case_bad_atom),
        ("unsupported_operation", _case_unsupported_operation),
        ("bad_destination", _case_bad_destination),
        ("no_record_no_execution", _case_no_record_no_execution),
    ]
    results = []
    for name, fn in cases:
        try:
            ok = bool(fn())
            detail = "passed" if ok else "not_rejected"
        except Exception as exc:  # noqa: BLE001
            ok = False
            detail = f"error:{type(exc).__name__}:{exc}"
        results.append(CounterexampleResult(name, ok, detail))

    return CoverageReport(
        covered_classes=covered,
        missing_classes=missing,
        event_sources=[s.value for s in EventSource
                       if s in EVENT_TO_OPERATOR],
        route_ok=route_ok,
        operator_ok=operator_ok,
        counterexamples=results,
    )
