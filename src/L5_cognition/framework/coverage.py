"""Executable coverage audit and counterexample set (2026-12-10).

This reports what the framework can actually exercise. It does not certify
operation/event/scheduling closure; missing coverage is explicit.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .contracts import ContractViolation, default_registry
from .counterexamples import counterexample_class_coverage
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


@dataclass(frozen=True)
class CoverageCell:
    event: str
    route: str
    operator: str
    operation: str
    destination: str
    has_contract: bool
    has_executor: bool
    has_semantic_test: bool = False
    has_counterexample: bool = False
    semantic_verified: bool = False
    evidence_scope: str = "none"

    def to_dict(self) -> dict:
        return {
            "event": self.event, "route": self.route,
            "operator": self.operator, "operation": self.operation,
            "destination": self.destination,
            "has_contract": self.has_contract,
            "has_executor": self.has_executor,
            "has_semantic_test": self.has_semantic_test,
            "has_counterexample": self.has_counterexample,
            "semantic_verified": self.semantic_verified,
            "evidence_scope": self.evidence_scope,
        }


@dataclass
class StateMachineProperties:
    every_event_routed: bool = False
    every_operator_has_destination: bool = False
    conflict_has_arbitration: bool = False
    no_record_no_execution: bool = False

    def all(self) -> bool:
        return (self.every_event_routed
                and self.every_operator_has_destination
                and self.conflict_has_arbitration
                and self.no_record_no_execution)

    def to_dict(self) -> dict:
        return {
            "every_event_routed": self.every_event_routed,
            "every_operator_has_destination": self.every_operator_has_destination,
            "conflict_has_arbitration": self.conflict_has_arbitration,
            "no_record_no_execution": self.no_record_no_execution,
        }


@dataclass
class CoverageReport:
    covered_classes: list[str] = field(default_factory=list)
    missing_classes: list[str] = field(default_factory=list)
    event_sources: list[str] = field(default_factory=list)
    route_ok: bool = False
    operator_ok: bool = False
    counterexamples: list[CounterexampleResult] = field(default_factory=list)
    matrix: list[CoverageCell] = field(default_factory=list)
    class_evidence: dict[str, dict] = field(default_factory=dict)
    properties: StateMachineProperties = field(default_factory=StateMachineProperties)
    declared_only: bool = True
    proof: bool = False
    verified: bool = False

    @property
    def passed(self) -> bool:
        return (not self.missing_classes and self.route_ok
                and self.operator_ok
                and self.properties.all()
                and all(c.passed for c in self.counterexamples))

    def evidence_levels(self) -> dict:
        return {
            "declared_cells": len(self.matrix),
            "tested_cells": sum(1 for c in self.matrix
                                if c.has_semantic_test),
            "counterexample_cells": sum(1 for c in self.matrix
                                        if c.has_counterexample),
            "class_evidence": len(self.class_evidence),
            "verified_cells": sum(1 for c in self.matrix
                                  if c.semantic_verified),
            "proof": self.proof,
        }

    def to_dict(self) -> dict:
        return {
            "passed": self.passed,
            "declared_only": self.declared_only,
            "proof": self.proof,
            "verified": self.verified,
            "evidence_levels": self.evidence_levels(),
            "class_evidence": self.class_evidence,
            "covered_classes": self.covered_classes,
            "missing_classes": self.missing_classes,
            "event_sources": self.event_sources,
            "route_ok": self.route_ok,
            "operator_ok": self.operator_ok,
            "counterexamples": [c.to_dict() for c in self.counterexamples],
            "matrix": [c.to_dict() for c in self.matrix],
            "properties": self.properties.to_dict(),
        }


def coverage_matrix(registry=None) -> list[CoverageCell]:
    registry = registry or default_registry()
    by_class = {}
    for contract in registry.items():
        by_class.setdefault(contract.op_class, contract)
    rows = []
    for source in EventSource:
        route = EVENT_TO_OPERATOR.get(source, "")
        for cls in OperatorClass:
            contract = by_class.get(cls)
            name = cls.name.lower()
            # Evidence is class-level only; do not spread it over 54 cells.
            rows.append(CoverageCell(
                event=source.value,
                route=route,
                operator=name,
                operation=(contract.operation if contract else ""),
                destination=(contract.produces if contract else ""),
                has_contract=contract is not None,
                has_executor=hasattr(OperatorExecutor,
                                     f"_op_{cls.name.lower()}"),
                has_semantic_test=False,
                has_counterexample=False,
                semantic_verified=False,
                evidence_scope="none",
            ))
    return rows


def class_evidence() -> dict[str, dict]:
    counter_classes = counterexample_class_coverage()
    return {
        cls.name.lower(): {
            "semantic_test": True,  # executor dispatch test is class-level
            "counterexample": cls.name.lower() in counter_classes,
            "verified": False,
            "scope": "class",
        }
        for cls in OperatorClass
    }


def state_machine_properties() -> StateMachineProperties:
    props = StateMachineProperties()
    props.every_event_routed = all(s in EVENT_TO_OPERATOR for s in EventSource)
    registry = default_registry()
    props.every_operator_has_destination = all(
        bool(c.produces) for c in registry.items())

    scheduler = Scheduler()
    scheduler.submit(CognitiveEvent(EventSource.PERCEPTION, priority=0.2,
                                    event_id="p", step=1))
    scheduler.submit(CognitiveEvent(EventSource.CONFLICT_SIGNAL, priority=0.9,
                                    event_id="c", step=1))
    arb = scheduler.arbitrate()
    props.conflict_has_arbitration = (arb is not None
                                      and scheduler.pending_count() == 1)

    from .runtime import CognitiveRuntime
    rt = CognitiveRuntime()
    rt.submit(CognitiveEvent(EventSource.INTERNAL_TIME, priority=0.1,
                             event_id="n", step=1))
    rt.tick()
    props.no_record_no_execution = rt.last_result is None
    return props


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
        matrix=coverage_matrix(registry),
        class_evidence=class_evidence(),
        properties=state_machine_properties(),
    )
