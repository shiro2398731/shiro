"""Parallel composition lanes with isolated executors/stores.

Only independent branches run concurrently. Lanes never share mutable
EpisodicStore/StateStore; merging shared state is not implemented.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from .composition import Composition, CompositionResult, CompositionRunner
from .executor import OperatorExecutor, OperatorResult


@dataclass
class ParallelLaneResult:
    index: int
    ok: bool
    result: CompositionResult | None
    error: str

    def to_dict(self) -> dict:
        return {
            "index": self.index,
            "ok": self.ok,
            "error": self.error,
            "result": None if self.result is None else self.result.to_dict(),
        }


@dataclass
class ParallelResult:
    ok: bool
    lanes: list[ParallelLaneResult] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"ok": self.ok, "lanes": [x.to_dict() for x in self.lanes]}


class ParallelCompositionRunner:
    def __init__(self, executor_factory=OperatorExecutor,
                 max_workers: int | None = None):
        self.executor_factory = executor_factory
        self.max_workers = max_workers

    def _run_lane(self, index: int, lane: Composition, inputs,
                  rollback: bool, partial_commit: bool):
        try:
            runner = CompositionRunner(self.executor_factory())
            result = runner.run(
                lane, inputs, rollback=rollback,
                partial_commit=partial_commit)
            return ParallelLaneResult(index, result.ok, result, "")
        except Exception as exc:  # noqa: BLE001
            return ParallelLaneResult(
                index, False, None, f"{type(exc).__name__}:{exc}")

    def run(self, lanes, inputs_per_lane, rollback: bool = True,
            partial_commit: bool = False) -> ParallelResult:
        if len(lanes) != len(inputs_per_lane):
            raise ValueError("lanes and inputs_per_lane must have equal length")
        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            futures = [
                pool.submit(self._run_lane, i, lane, inputs,
                            rollback, partial_commit)
                for i, (lane, inputs) in enumerate(
                    zip(lanes, inputs_per_lane))
            ]
            rows = [f.result() for f in futures]
        return ParallelResult(all(r.ok for r in rows), rows)
