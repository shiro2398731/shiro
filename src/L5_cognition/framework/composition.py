"""Composition: concrete tasks are factor combinations, not new modules.

Semantics:
- explicit DAG edges, or linear edges when omitted;
- topological execution; a step's inputs are its parents' outputs;
- failed step stops dependents and skips them;
- partial_commit=True keeps completed work; default rolls back both stores.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from src.L5_cognition.operators import CLASS_LABELS, OperatorRecord

from .executor import OperatorContext, OperatorExecutor, OperatorResult


class CompositionError(Exception):
    pass


@dataclass(frozen=True)
class Composition:
    name: str
    steps: tuple[OperatorRecord, ...]
    edges: tuple[tuple[int, int], ...] = ()

    def classes(self) -> list[str]:
        return [CLASS_LABELS[r.op_class] for r in self.steps]

    def to_dict(self) -> dict:
        return {"name": self.name, "classes": self.classes(),
                "steps": [r.to_dict() for r in self.steps],
                "edges": [list(e) for e in self.edges]}


def compose(name: str, steps, edges=()) -> Composition:
    rows = tuple(steps)
    if not rows:
        raise ValueError("composition requires at least one step")
    if not all(isinstance(r, OperatorRecord) for r in rows):
        raise TypeError("composition steps must be OperatorRecord")
    clean_edges = tuple((int(a), int(b)) for a, b in edges)
    n = len(rows)
    for a, b in clean_edges:
        if a < 0 or b < 0 or a >= n or b >= n:
            raise CompositionError(f"edge out of range: {a}->{b}")
        if a == b:
            raise CompositionError("self edge is not allowed")
    return Composition(name=name, steps=rows, edges=clean_edges)


@dataclass
class CompositionResult:
    ok: bool
    completed: int
    failed_step: int | None
    error: str
    rolled_back: bool
    results: list[OperatorResult] = field(default_factory=list)
    exit_requests: list = field(default_factory=list)
    executed_order: list[int] = field(default_factory=list)
    skipped: list[int] = field(default_factory=list)
    partial_commit: bool = False

    def __post_init__(self):
        if self.partial_commit and self.rolled_back:
            raise CompositionError(
                "partial_commit and rolled_back are mutually exclusive")

    def to_dict(self) -> dict:
        return {
            "ok": self.ok,
            "completed": self.completed,
            "failed_step": self.failed_step,
            "error": self.error,
            "rolled_back": self.rolled_back,
            "exit_requests": len(self.exit_requests),
            "executed_order": list(self.executed_order),
            "skipped": list(self.skipped),
            "partial_commit": self.partial_commit,
        }


def _parents(composition: Composition) -> dict[int, set[int]]:
    n = len(composition.steps)
    if composition.edges:
        parents = {i: set() for i in range(n)}
        for a, b in composition.edges:
            parents[b].add(a)
    else:
        parents = {i: ({i - 1} if i > 0 else set()) for i in range(n)}
    return parents


def _toposort(composition: Composition) -> list[int]:
    n = len(composition.steps)
    parents = _parents(composition)
    children = {i: set() for i in range(n)}
    indegree = {i: len(parents[i]) for i in range(n)}
    for i, ps in parents.items():
        for p in ps:
            children[p].add(i)
    ready = deque(i for i in range(n) if indegree[i] == 0)
    order = []
    while ready:
        i = ready.popleft()
        order.append(i)
        for child in sorted(children[i]):
            indegree[child] -= 1
            if indegree[child] == 0:
                ready.append(child)
    if len(order) != n:
        raise CompositionError("dependency cycle")
    return order


class CompositionRunner:
    """Ordered/DAG composition runner.

    Rollback contract:
    - partial_commit=True implies rolled_back=False (mutually exclusive);
    - partial_commit retains completed steps and their ExitRequests;
    - default rollback restores both stores and discards uncommitted exits;
    - failure stops the composition; all unexecuted nodes are in skipped;
    - results keep successful-step diagnostics; first-step failure has
      completed=0 and results=[].
    """

    def __init__(self, executor: OperatorExecutor | None = None,
                 state_store=None):
        self.executor = executor or OperatorExecutor()
        self.state_store = state_store

    def run(self, composition: Composition, initial_inputs,
            context: OperatorContext | None = None,
            rollback: bool = True,
            partial_commit: bool = False) -> CompositionResult:
        order = _toposort(composition)
        parents = _parents(composition)
        snapshot = self.executor.store.snapshot()
        state_snapshot = (self.state_store.snapshot()
                          if self.state_store is not None else None)
        results: list[OperatorResult] = []
        exits = []
        outputs: dict[int, object] = {}
        completed: set[int] = set()
        executed: list[int] = []
        effective_rollback = bool(rollback and not partial_commit)

        def fail(index, error):
            skipped = [i for i in order if i not in completed and i != index]
            if effective_rollback:
                self.executor.store.restore(snapshot)
                if self.state_store is not None and state_snapshot is not None:
                    self.state_store.restore(state_snapshot)
                committed_exits = []
            else:
                committed_exits = exits
            return CompositionResult(
                ok=False, completed=len(results), failed_step=index,
                error=error, rolled_back=effective_rollback,
                results=results, exit_requests=committed_exits,
                executed_order=executed, skipped=skipped,
                partial_commit=partial_commit)

        for index in order:
            ps = parents[index]
            if any(p not in completed for p in ps):
                # A dependency failed or was skipped; this node is skipped.
                continue
            if ps:
                inputs = [outputs[p] for p in sorted(ps) if p in outputs]
            else:
                inputs = list(initial_inputs)
            if not inputs:
                return fail(index, "no input for step")
            try:
                result = self.executor.execute(
                    composition.steps[index], inputs, context)
            except Exception as exc:  # noqa: BLE001
                return fail(index, f"{type(exc).__name__}:{exc}")
            if not result.ok:
                return fail(index, result.error or "operator_not_ok")
            results.append(result)
            completed.add(index)
            executed.append(index)
            if result.state is not None:
                outputs[index] = result.state
            if result.exit_request is not None:
                exits.append(result.exit_request)
        return CompositionResult(
            ok=True, completed=len(results), failed_step=None, error="",
            rolled_back=False, results=results, exit_requests=exits,
            executed_order=executed, skipped=[], partial_commit=partial_commit)
