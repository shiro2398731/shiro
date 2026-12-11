"""Executable operator transition contracts (2026-12-10).

A contract is not a docstring: it has input-count preconditions, postcondition
predicates, failure modes, idempotence and output destination. The executor can
enforce it in strict mode.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Sequence

from src.L5_cognition.operators import OperatorClass, OperatorRecord

Predicate = Callable[[Sequence[Any], Any], bool]


class ContractViolation(Exception):
    pass


@dataclass(frozen=True)
class TransitionContract:
    op_class: OperatorClass
    operation: str
    min_inputs: int = 1
    max_inputs: int | None = None
    requires: tuple[str, ...] = ()
    ensures: tuple[str, ...] = ()
    failures: tuple[str, ...] = ()
    idempotent: bool = False
    produces: str = "workspace"
    pre: Predicate | None = None
    post: Predicate | None = None

    def check_pre(self, inputs: Sequence[Any]) -> list[str]:
        issues = []
        if len(inputs) < self.min_inputs:
            issues.append(f"needs >= {self.min_inputs} input(s)")
        if self.max_inputs is not None and len(inputs) > self.max_inputs:
            issues.append(f"needs <= {self.max_inputs} input(s)")
        if self.pre is not None and not self.pre(inputs, None):
            issues.append("precondition predicate failed")
        return issues

    def check_post(self, inputs: Sequence[Any], result: Any) -> list[str]:
        issues = []
        if not bool(getattr(result, "ok", False)):
            issues.append("result is not ok")
        state = getattr(result, "state", None)
        if state is not None and self.produces:
            actual = getattr(state.destination, "value", None)
            if actual != self.produces:
                issues.append(
                    f"destination {actual!r} != produces {self.produces!r}")
        if self.post is not None and not self.post(inputs, result):
            issues.append("postcondition predicate failed")
        return issues

    def to_dict(self) -> dict:
        return {
            "class": self.op_class.name.lower(),
            "operation": self.operation,
            "min_inputs": self.min_inputs,
            "max_inputs": self.max_inputs,
            "requires": list(self.requires),
            "ensures": list(self.ensures),
            "failures": list(self.failures),
            "idempotent": self.idempotent,
            "produces": self.produces,
        }


class ContractRegistry:
    def __init__(self):
        self._items: dict[tuple[OperatorClass, str], TransitionContract] = {}

    def register(self, contract: TransitionContract) -> None:
        self._items[(contract.op_class, contract.operation)] = contract

    def get(self, record: OperatorRecord) -> TransitionContract | None:
        return self._items.get((record.op_class, record.operation))

    def items(self) -> list[TransitionContract]:
        return list(self._items.values())

    def classes(self) -> list[OperatorClass]:
        return sorted({k[0] for k in self._items}, key=lambda c: int(c))

    def validate(self, record: OperatorRecord, inputs: Sequence[Any],
                 result: Any) -> list[str]:
        contract = self.get(record)
        if contract is None:
            return ["no contract"]
        return (contract.check_pre(inputs) +
                contract.check_post(inputs, result))


def _gate_selected(inputs, result):
    if result is None or result.state is None:
        return False
    return result.state.meta.get("gate") == "selected"


def _maintain_refreshed(inputs, result):
    if result is None or result.state is None:
        return False
    before = int(inputs[0].meta.get("refreshes", 0))
    return int(result.state.meta.get("refreshes", 0)) > before


def _transform_is_str(inputs, result):
    return result is not None and isinstance(result.state.content, str)


def _relation_is_dict(inputs, result):
    return result is not None and isinstance(result.state.content, dict)


def _confidence_in_range(inputs, result):
    return result is not None and 0.0 <= float(result.state.confidence) <= 1.0


def _semantic_generated(inputs, result):
    return (result is not None
            and isinstance(result.state.content, str)
            and result.state.provenance == "generated")


def _retrieved_text(inputs, result):
    return (result is not None
            and isinstance(result.state.content, str)
            and result.state.provenance == "retrieved")


def _pool_retrieved(inputs, result):
    return (result is not None
            and isinstance(result.state.content, dict)
            and result.state.provenance == "retrieved")


def _pool_selected(inputs, result):
    return (result is not None
            and isinstance(result.state.content, str)
            and result.state.provenance == "selected")


def _encoded_turn(inputs, result):
    return (result is not None
            and result.state.provenance == "encoded"
            and bool(result.state.meta.get("encoded")))


def _anchored_turn(inputs, result):
    return (result is not None
            and result.state.provenance == "anchored"
            and bool(result.state.meta.get("anchored")))


def _decayed(inputs, result):
    return (result is not None
            and result.state.provenance == "decayed"
            and int(result.state.meta.get("decayed", 0)) >= 0)


def _consolidated(inputs, result):
    return (result is not None
            and result.state.provenance == "consolidated"
            and "consolidated" in result.state.meta)


def _generated_marked(inputs, result):
    return (result is not None and result.state.provenance == "generated"
            and isinstance(result.state.content, dict))


def _encoded_long_term(inputs, result):
    return (result is not None and result.state.destination.value == "long_term"
            and bool(result.state.handle))


def _retrieved_workspace(inputs, result):
    return (result is not None and result.state.destination.value == "workspace")


def _language_exit(inputs, result):
    return (result is not None and result.exit_request is not None
            and result.exit_request.kind.value == "language")


def _monitor_marked(inputs, result):
    return result is not None and bool(result.state.meta.get("monitored"))


def default_registry() -> ContractRegistry:
    reg = ContractRegistry()
    reg.register(TransitionContract(
        OperatorClass.GATE, "select", min_inputs=1, max_inputs=None,
        requires=(">=1 state",), ensures=("gate selected",),
        failures=("no input",), idempotent=True, produces="workspace",
        pre=lambda xs, r: len(xs) >= 1, post=_gate_selected))
    reg.register(TransitionContract(
        OperatorClass.MAINTAIN, "refresh", min_inputs=1, max_inputs=1,
        requires=("one active state",), ensures=("refresh counter grows",),
        failures=("no state",), idempotent=False, produces="workspace",
        pre=lambda xs, r: len(xs) == 1, post=_maintain_refreshed))
    reg.register(TransitionContract(
        OperatorClass.TRANSFORM, "recode", min_inputs=1, max_inputs=1,
        requires=("one state",), ensures=("content is recoded as str",),
        failures=("no state",), idempotent=True, produces="workspace",
        pre=lambda xs, r: len(xs) == 1, post=_transform_is_str))
    reg.register(TransitionContract(
        OperatorClass.ASSOCIATE, "match", min_inputs=2, max_inputs=2,
        requires=("two states",), ensures=("relation is a dict",),
        failures=("fewer than two states",), idempotent=True,
        produces="workspace", pre=lambda xs, r: len(xs) == 2,
        post=_relation_is_dict))
    reg.register(TransitionContract(
        OperatorClass.ASSIGN, "confidence", min_inputs=1, max_inputs=1,
        requires=("one state",), ensures=("confidence in [0,1]",),
        failures=("no state",), idempotent=True, produces="workspace",
        pre=lambda xs, r: len(xs) == 1, post=_confidence_in_range))
    reg.register(TransitionContract(
        OperatorClass.GENERATE, "hypothesis", min_inputs=1, max_inputs=1,
        requires=("one source state",), ensures=("generated marker",),
        failures=("no source",), idempotent=False, produces="workspace",
        pre=lambda xs, r: len(xs) == 1, post=_generated_marked))
    reg.register(TransitionContract(
        OperatorClass.GENERATE, "semantic_reply", min_inputs=1, max_inputs=1,
        requires=("one prompt state",), ensures=("generated text",),
        failures=("no generator or empty text",), idempotent=False,
        produces="workspace", pre=lambda xs, r: len(xs) == 1,
        post=_semantic_generated))
    reg.register(TransitionContract(
        OperatorClass.CONSOLIDATE, "encode", min_inputs=1, max_inputs=1,
        requires=("one state",), ensures=("stored and long-term",),
        failures=("no state",), idempotent=False, produces="long_term",
        pre=lambda xs, r: len(xs) == 1, post=_encoded_long_term))
    reg.register(TransitionContract(
        OperatorClass.CONSOLIDATE, "retrieve", min_inputs=1, max_inputs=1,
        requires=("one stored handle",), ensures=("workspace state",),
        failures=("missing episode",), idempotent=True, produces="workspace",
        pre=lambda xs, r: len(xs) == 1, post=_retrieved_workspace))
    reg.register(TransitionContract(
        OperatorClass.CONSOLIDATE, "candidate", min_inputs=1, max_inputs=1,
        requires=("one prompt state",), ensures=("retrieved text",),
        failures=("no provider or empty candidate",), idempotent=False,
        produces="workspace", pre=lambda xs, r: len(xs) == 1,
        post=_retrieved_text))
    reg.register(TransitionContract(
        OperatorClass.CONSOLIDATE, "anchor_turn", min_inputs=1, max_inputs=1,
        requires=("one turn state",), ensures=("anchored marker",),
        failures=("no anchor provider",), idempotent=True, produces="long_term",
        pre=lambda xs, r: len(xs) == 1, post=_anchored_turn))
    reg.register(TransitionContract(
        OperatorClass.CONSOLIDATE, "consolidate_pending", min_inputs=1, max_inputs=1,
        requires=("one state",), ensures=("consolidated marker",),
        failures=("no consolidator",), idempotent=False, produces="long_term",
        pre=lambda xs, r: len(xs) == 1, post=_consolidated))
    reg.register(TransitionContract(
        OperatorClass.CONSOLIDATE, "decay_turns", min_inputs=1, max_inputs=1,
        requires=("one state",), ensures=("decayed marker",),
        failures=("no decay provider",), idempotent=False, produces="long_term",
        pre=lambda xs, r: len(xs) == 1, post=_decayed))
    reg.register(TransitionContract(
        OperatorClass.CONSOLIDATE, "encode_turn", min_inputs=1, max_inputs=1,
        requires=("one turn state",), ensures=("encoded marker",),
        failures=("no encoder",), idempotent=False, produces="long_term",
        pre=lambda xs, r: len(xs) == 1, post=_encoded_turn))
    reg.register(TransitionContract(
        OperatorClass.CONSOLIDATE, "retrieve_pool", min_inputs=1, max_inputs=1,
        requires=("one prompt state",), ensures=("candidate pool dict",),
        failures=("no provider or invalid pool",), idempotent=False,
        produces="workspace", pre=lambda xs, r: len(xs) == 1,
        post=_pool_retrieved))
    reg.register(TransitionContract(
        OperatorClass.CONSOLIDATE, "retrieve_hot", min_inputs=1, max_inputs=1,
        requires=("one prompt state",), ensures=("candidate pool dict",),
        failures=("no provider or invalid pool",), idempotent=False,
        produces="workspace", pre=lambda xs, r: len(xs) == 1,
        post=_pool_retrieved))
    reg.register(TransitionContract(
        OperatorClass.CONSOLIDATE, "retrieve_archive", min_inputs=1, max_inputs=1,
        requires=("one candidate pool",), ensures=("merged pool dict",),
        failures=("no provider or invalid pool",), idempotent=False,
        produces="workspace", pre=lambda xs, r: len(xs) == 1,
        post=_pool_retrieved))
    reg.register(TransitionContract(
        OperatorClass.ASSOCIATE, "match_pool", min_inputs=1, max_inputs=1,
        requires=("one candidate pool",), ensures=("selected text",),
        failures=("no matcher or empty match",), idempotent=False,
        produces="workspace", pre=lambda xs, r: len(xs) == 1,
        post=_pool_selected))
    reg.register(TransitionContract(
        OperatorClass.OUTPUT, "language", min_inputs=1, max_inputs=1,
        requires=("one state",), ensures=("language ExitRequest",),
        failures=("no state",), idempotent=False, produces="language",
        pre=lambda xs, r: len(xs) == 1, post=_language_exit))
    reg.register(TransitionContract(
        OperatorClass.META, "monitor", min_inputs=1, max_inputs=1,
        requires=("one state",), ensures=("monitored marker",),
        failures=("no state",), idempotent=True, produces="meta",
        pre=lambda xs, r: len(xs) == 1, post=_monitor_marked))
    return reg
