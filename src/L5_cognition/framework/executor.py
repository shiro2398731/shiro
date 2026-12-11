"""Unified operator executor (2026-12-10).

Only OperatorRecord is accepted. A string/MentalAction is not a cognitive
operation in this layer; old actions are migration inputs only.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field, replace
from typing import Any, Sequence

from src.L5_cognition.operators import CLASS_LABELS, OperatorClass, OperatorRecord
from .contracts import (ContractRegistry, ContractViolation,
                        default_registry)
from .events import CognitiveEvent, EventSource
from .exit import ExitKind, ExitRequest
from .state import Destination, InfoState, Structure, TimePosition


class OperatorError(Exception):
    pass


@dataclass
class OperatorContext:
    step: int = 0
    value: float = 0.5
    meta: dict = field(default_factory=dict)


@dataclass
class OperatorResult:
    ok: bool
    state: InfoState | None
    record: OperatorRecord
    exit_request: ExitRequest | None = None
    emitted: tuple[CognitiveEvent, ...] = ()
    error: str = ""

    def to_dict(self) -> dict:
        return {
            "ok": self.ok,
            "class": CLASS_LABELS[self.record.op_class],
            "operation": self.record.operation,
            "destination": (None if self.state is None
                            else self.state.destination.value),
            "exit": (None if self.exit_request is None
                     else self.exit_request.to_dict()),
            "emitted": [e.to_dict() for e in self.emitted],
            "error": self.error,
        }


class EpisodicStore:
    def __init__(self):
        self._items: dict[str, InfoState] = {}

    def put(self, state: InfoState) -> str:
        key = state.handle or f"item:{len(self._items)}"
        state.handle = key
        self._items[key] = copy.deepcopy(state)
        return key

    def get(self, handle: str) -> InfoState | None:
        row = self._items.get(str(handle))
        return None if row is None else copy.deepcopy(row)

    def snapshot(self) -> dict:
        return {k: copy.deepcopy(v) for k, v in self._items.items()}

    def restore(self, snapshot: dict) -> None:
        self._items = {k: copy.deepcopy(v) for k, v in snapshot.items()}

    def __len__(self) -> int:
        return len(self._items)


class OperatorExecutor:
    def __init__(self, store: EpisodicStore | None = None,
                 contracts: ContractRegistry | None = None,
                 strict_contracts: bool = True,
                 semantic_generator=None,
                 memory_candidate_provider=None,
                 memory_pool_provider=None,
                 memory_matcher=None,
                 memory_archive_provider=None,
                 memory_encoder=None,
                 memory_anchor=None,
                 memory_decay=None,
                 memory_consolidator=None):
        self.store = store or EpisodicStore()
        self.contracts = contracts or default_registry()
        self.strict_contracts = bool(strict_contracts)
        self.semantic_generator = semantic_generator
        self.memory_candidate_provider = memory_candidate_provider
        self.memory_pool_provider = memory_pool_provider
        self.memory_matcher = memory_matcher
        self.memory_archive_provider = memory_archive_provider
        self.memory_encoder = memory_encoder
        self.memory_anchor = memory_anchor
        self.memory_decay = memory_decay
        self.memory_consolidator = memory_consolidator

    def execute(self, record: OperatorRecord,
                inputs: Sequence[InfoState],
                context: OperatorContext | None = None) -> OperatorResult:
        if not isinstance(record, OperatorRecord):
            raise TypeError("OperatorExecutor accepts OperatorRecord only")
        rows = list(inputs)
        if not rows:
            raise ValueError("operator requires at least one InfoState")
        ctx = context or OperatorContext()
        target = (record.target or "").strip()
        target_ops = {
            (OperatorClass.GATE, "select"),
            (OperatorClass.CONSOLIDATE, "retrieve"),
        }
        if (target not in self._TARGET_WILDCARDS
                and (record.op_class, record.operation) not in target_ops):
            raise OperatorError(
                f"target not supported for {record.op_class.name.lower()}."
                f"{record.operation}: {target}")
        contract = self.contracts.get(record)
        if self.strict_contracts and contract is not None:
            issues = contract.check_pre(rows)
            if issues:
                raise ContractViolation("pre: " + "; ".join(issues))
        handler = getattr(self, f"_op_{record.op_class.name.lower()}")
        result = handler(record, rows, ctx)
        if result.state is not None:
            self._apply_record_factors(result.state, record)
        if self.strict_contracts and contract is not None:
            issues = contract.check_post(rows, result)
            if issues:
                raise ContractViolation("post: " + "; ".join(issues))
        return result

    @staticmethod
    def _apply_record_factors(state: InfoState, record: OperatorRecord) -> None:
        """Consume the five-tuple factors, not just log them."""
        structure_values = {s.value for s in Structure}
        time_values = {t.value for t in TimePosition}
        destination_values = {d.value for d in Destination}
        if record.structure in structure_values:
            state.structure = Structure(record.structure)
        if record.time_position in time_values:
            state.time_position = TimePosition(record.time_position)
        # "workspace" is the migration/default wildcard used by old records.
        # An explicit destination must agree with the contract.
        if record.destination in destination_values and record.destination != "workspace":
            state.destination = Destination(record.destination)

    # ----- target selection -----
    _TARGET_WILDCARDS = frozenset({
        "", "target", "x", "heard", "incoming", "cue", "workspace",
        "distractor",
    })

    @classmethod
    def _targeted(cls, record: OperatorRecord, rows: Sequence[InfoState]):
        target = (record.target or "").strip()
        if target in cls._TARGET_WILDCARDS:
            return list(rows)
        matches = [r for r in rows if str(r.handle) == target]
        if not matches:
            raise OperatorError(f"unknown target: {target}")
        return matches

    # ----- I gate -----
    def _op_gate(self, record, rows, ctx):
        candidates = self._targeted(record, rows)
        state = copy.deepcopy(candidates[0])
        if record.operation == "select":
            if len(candidates) > 1:
                state = copy.deepcopy(max(candidates, key=lambda x: x.salience))
            state.destination = Destination.WORKSPACE
            state.meta["gate"] = "selected"
        elif record.operation == "inhibit":
            state.salience = 0.0
            state.destination = Destination.DISCARD
            state.meta["gate"] = "inhibited"
        elif record.operation == "amplify":
            state.salience = min(1.0, float(state.salience) + 0.2)
            state.meta["gate"] = "amplified"
        elif record.operation == "switch":
            state.meta["gate"] = "switched"
        else:
            return self._unsupported(record, state)
        return OperatorResult(True, state, record)

    # ----- II maintain -----
    def _op_maintain(self, record, rows, ctx):
        state = copy.deepcopy(rows[0])
        if record.operation == "refresh":
            state.meta["refreshes"] = int(state.meta.get("refreshes", 0)) + 1
        elif record.operation == "protect":
            state.meta["protected"] = True
        elif record.operation == "hold":
            state.meta["held"] = True
        else:
            return self._unsupported(record, state)
        return OperatorResult(True, state, record)

    # ----- III transform -----
    def _op_transform(self, record, rows, ctx):
        state = copy.deepcopy(rows[0])
        if record.operation == "recode":
            state.content = str(state.content)
            state.meta["transformed"] = "recode"
        elif record.operation == "decompose":
            content = state.content
            state.content = tuple(content) if isinstance(content, (list, tuple)) else (content,)
            state.meta["transformed"] = "decompose"
        elif record.operation == "recompose":
            content = state.content
            state.content = "".join(str(x) for x in content) if isinstance(content, (list, tuple)) else str(content)
            state.meta["transformed"] = "recompose"
        else:
            return self._unsupported(record, state)
        state.destination = Destination.WORKSPACE
        return OperatorResult(True, state, record)

    # ----- IV associate -----
    def _op_associate(self, record, rows, ctx):
        if record.operation == "match_pool":
            if self.memory_matcher is None:
                return self._unsupported(record, rows[0],
                                         "no_memory_matcher")
            state = copy.deepcopy(rows[0])
            text = self.memory_matcher(state.content)
            if not text:
                return self._unsupported(record, state, "empty_match")
            state.content = str(text)
            state.provenance = "selected"
            state.destination = Destination.WORKSPACE
            return OperatorResult(True, state, record)
        if len(rows) < 2:
            raise ValueError("associate requires at least two InfoState")
        a, b = rows[0], rows[1]
        state = copy.deepcopy(a)
        state.content = {
            "relation": record.operation,
            "handles": [a.handle, b.handle],
            "structures": [a.structure.value, b.structure.value],
        }
        state.structure = (Structure.SIMILARITY if record.operation in
                           ("match", "compare") else Structure.NONE)
        state.destination = Destination.WORKSPACE
        return OperatorResult(True, state, record)

    # ----- V assign -----
    def _op_assign(self, record, rows, ctx):
        state = copy.deepcopy(rows[0])
        if record.operation == "confidence":
            state.confidence = max(0.0, min(1.0, float(ctx.value)))
        elif record.operation == "valence":
            state.valence = max(-1.0, min(1.0, float(ctx.value)))
        elif record.operation == "salience":
            state.salience = max(0.0, min(1.0, float(ctx.value)))
        elif record.operation == "provenance":
            state.provenance = str(ctx.meta.get("provenance", state.provenance))
        else:
            return self._unsupported(record, state)
        return OperatorResult(True, state, record)

    # ----- VI generate -----
    def _op_generate(self, record, rows, ctx):
        state = copy.deepcopy(rows[0])
        if record.operation == "hypothesis":
            state.content = {"generated": True, "from": state.content}
            state.provenance = "generated"
            state.confidence = min(float(state.confidence), 0.3)
        elif record.operation == "predict":
            state.content = {"prediction": True, "from": state.content}
            state.provenance = "generated"
        elif record.operation == "semantic_reply":
            if self.semantic_generator is None:
                return self._unsupported(record, state, "no_semantic_generator")
            text = self.semantic_generator(str(state.content))
            if not text:
                return self._unsupported(record, state, "empty_semantic_reply")
            state.content = str(text)
            state.provenance = "generated"
            state.confidence = min(float(state.confidence), 0.7)
        else:
            return self._unsupported(record, state)
        state.destination = Destination.WORKSPACE
        return OperatorResult(True, state, record)

    # ----- VII consolidate / retrieve -----
    def _op_consolidate(self, record, rows, ctx):
        state = copy.deepcopy(rows[0])
        if record.operation == "consolidate_pending":
            if self.memory_consolidator is None:
                return self._unsupported(record, state,
                                         "no_memory_consolidator")
            trace = self.memory_consolidator()
            state.meta["consolidated"] = trace is not None
            state.provenance = "consolidated"
            state.destination = Destination.LONG_TERM
        elif record.operation == "decay_turns":
            if self.memory_decay is None:
                return self._unsupported(record, state, "no_memory_decay")
            count = self.memory_decay(float(ctx.value))
            state.meta["decayed"] = int(count)
            state.provenance = "decayed"
            state.destination = Destination.LONG_TERM
        elif record.operation == "anchor_turn":
            if self.memory_anchor is None:
                return self._unsupported(record, state,
                                         "no_memory_anchor")
            self.memory_anchor(str(state.content), dict(ctx.meta))
            state.provenance = "anchored"
            state.destination = Destination.LONG_TERM
            state.meta["anchored"] = True
        elif record.operation == "encode_turn":
            if self.memory_encoder is None:
                return self._unsupported(record, state,
                                         "no_memory_encoder")
            self.memory_encoder(str(state.content), dict(ctx.meta))
            state.provenance = "encoded"
            state.destination = Destination.LONG_TERM
            state.meta["encoded"] = True
        elif record.operation == "encode":
            key = self.store.put(state)
            state.handle = key
            state.destination = Destination.LONG_TERM
            state.meta["stored"] = key
        elif record.operation == "retrieve":
            target = (record.target or "").strip()
            if target not in self._TARGET_WILDCARDS:
                got = self.store.get(target)
            else:
                got = self.store.get(state.handle)
            if got is None:
                return self._unsupported(record, state, "missing_episode")
            state = got
            state.destination = Destination.WORKSPACE
        elif record.operation in ("retrieve_pool", "retrieve_hot"):
            if self.memory_pool_provider is None:
                return self._unsupported(record, state,
                                         "no_memory_pool_provider")
            data = self.memory_pool_provider(str(state.content))
            if not isinstance(data, dict):
                return self._unsupported(record, state, "invalid_memory_pool")
            state.content = data
            state.provenance = "retrieved"
            state.destination = Destination.WORKSPACE
        elif record.operation == "retrieve_archive":
            if self.memory_archive_provider is None:
                return self._unsupported(record, state,
                                         "no_memory_archive_provider")
            data = self.memory_archive_provider(state.content)
            if not isinstance(data, dict):
                return self._unsupported(record, state, "invalid_archive_pool")
            state.content = data
            state.provenance = "retrieved"
            state.destination = Destination.WORKSPACE
        elif record.operation == "candidate":
            if self.memory_candidate_provider is None:
                return self._unsupported(record, state,
                                         "no_memory_candidate_provider")
            text = self.memory_candidate_provider(str(state.content))
            if not text:
                return self._unsupported(record, state, "empty_memory_candidate")
            state.content = str(text)
            state.provenance = "retrieved"
            state.destination = Destination.WORKSPACE
        elif record.operation == "decay":
            state.salience = max(0.0, float(state.salience) * 0.5)
        elif record.operation == "reconstruct":
            state.meta["reconstructed"] = True
        else:
            return self._unsupported(record, state)
        return OperatorResult(True, state, record)

    # ----- VIII output / drive -----
    def _op_output(self, record, rows, ctx):
        state = copy.deepcopy(rows[0])
        if record.operation == "language":
            req = ExitRequest(ExitKind.LANGUAGE,
                              {"handle": state.handle,
                               "content": state.content},
                              provenance=state.provenance, step=ctx.step)
            state.destination = Destination.LANGUAGE
        elif record.operation == "action":
            req = ExitRequest(ExitKind.ACTION,
                              {"handle": state.handle},
                              provenance=state.provenance, step=ctx.step)
            state.destination = Destination.ACTION
        elif record.operation == "plan":
            state.meta["plan"] = True
            return OperatorResult(True, state, record)
        else:
            return self._unsupported(record, state)
        return OperatorResult(True, state, record, exit_request=req)

    # ----- IX meta -----
    def _op_meta(self, record, rows, ctx):
        state = copy.deepcopy(rows[0])
        if record.operation == "monitor":
            state.meta["monitored"] = True
        elif record.operation == "evaluate":
            state.meta["quality"] = float(ctx.value)
        elif record.operation == "interrupt":
            event = CognitiveEvent(
                source=EventSource.META_REQUEST,
                payload={"reason": record.target},
                priority=1.0,
                event_id=f"interrupt:{ctx.step}",
                step=ctx.step,
            )
            state.destination = Destination.META
            return OperatorResult(True, state, record, emitted=(event,))
        else:
            return self._unsupported(record, state)
        state.destination = Destination.META
        return OperatorResult(True, state, record)

    @staticmethod
    def _unsupported(record, state, reason="unsupported") -> OperatorResult:
        return OperatorResult(False, state, record,
                              error=f"{reason}:{record.operation}")
