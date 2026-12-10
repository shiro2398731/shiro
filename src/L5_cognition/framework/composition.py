"""Composition: concrete tasks are factor combinations, not new modules."""
from __future__ import annotations

from dataclasses import dataclass, field

from src.L5_cognition.operators import CLASS_LABELS, OperatorRecord

from .executor import OperatorContext, OperatorExecutor, OperatorResult


@dataclass(frozen=True)
class Composition:
    name: str
    steps: tuple[OperatorRecord, ...]

    def classes(self) -> list[str]:
        return [CLASS_LABELS[r.op_class] for r in self.steps]

    def to_dict(self) -> dict:
        return {"name": self.name, "classes": self.classes(),
                "steps": [r.to_dict() for r in self.steps]}


def compose(name: str, steps) -> Composition:
    rows = tuple(steps)
    if not rows:
        raise ValueError("composition requires at least one step")
    if not all(isinstance(r, OperatorRecord) for r in rows):
        raise TypeError("composition steps must be OperatorRecord")
    return Composition(name=name, steps=rows)


@dataclass
class CompositionResult:
    ok: bool
    completed: int
    failed_step: int | None
    error: str
    rolled_back: bool
    results: list[OperatorResult] = field(default_factory=list)
    exit_requests: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "ok": self.ok,
            "completed": self.completed,
            "failed_step": self.failed_step,
            "error": self.error,
            "rolled_back": self.rolled_back,
            "exit_requests": len(self.exit_requests),
        }


class CompositionRunner:
    """Ordered linear semantics: each step consumes the previous output.

    Rollback contract:
    - snapshots EpisodicStore and, if provided, StateStore;
    - on failure, restores both;
    - rolled_back=True discards uncommitted exit_requests;
    - results keep successful-step diagnostics; first-step failure has
      completed=0 and results=[].
    """

    def __init__(self, executor: OperatorExecutor | None = None,
                 state_store=None):
        self.executor = executor or OperatorExecutor()
        self.state_store = state_store

    def run(self, composition: Composition, initial_inputs,
            context: OperatorContext | None = None,
            rollback: bool = True) -> CompositionResult:
        snapshot = self.executor.store.snapshot()
        state_snapshot = (self.state_store.snapshot()
                          if self.state_store is not None else None)
        current = list(initial_inputs)
        results: list[OperatorResult] = []
        exit_requests = []

        def _fail(index, error):
            if rollback:
                self.executor.store.restore(snapshot)
                if self.state_store is not None and state_snapshot is not None:
                    self.state_store.restore(state_snapshot)
                committed_exits = []
            else:
                committed_exits = exit_requests
            return CompositionResult(
                ok=False, completed=len(results), failed_step=index,
                error=error, rolled_back=rollback,
                results=results, exit_requests=committed_exits)

        for index, record in enumerate(composition.steps):
            try:
                result = self.executor.execute(record, current, context)
            except Exception as exc:  # noqa: BLE001
                return _fail(index, f"{type(exc).__name__}:{exc}")
            if not result.ok:
                return _fail(index, result.error or "operator_not_ok")
            results.append(result)
            if result.exit_request is not None:
                exit_requests.append(result.exit_request)
            if result.state is not None:
                current = [result.state]
        return CompositionResult(
            ok=True, completed=len(results), failed_step=None, error="",
            rolled_back=False, results=results, exit_requests=exit_requests)
