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
    snapshot: dict | None = None

    def to_dict(self) -> dict:
        return {
            "index": self.index,
            "ok": self.ok,
            "error": self.error,
            "result": None if self.result is None else self.result.to_dict(),
            "snapshot_handles": ([] if self.snapshot is None
                                 else sorted(self.snapshot.keys())),
        }


@dataclass
class ParallelResult:
    ok: bool
    lanes: list[ParallelLaneResult] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"ok": self.ok, "lanes": [x.to_dict() for x in self.lanes]}

    def merge_episodic(self) -> dict:
        """Deterministic merge by lane order; same handle with different
        values is a conflict, never silently overwritten."""
        merged = {}
        signatures = {}
        conflicts = []
        for lane in self.lanes:
            if not lane.ok or lane.snapshot is None:
                continue
            for handle, state in lane.snapshot.items():
                signature = (repr(state.content), repr(state.to_dict()))
                if handle not in merged:
                    merged[handle] = state.to_dict()
                    signatures[handle] = signature
                elif signatures[handle] != signature:
                    conflicts.append({"handle": handle, "lane": lane.index})
        return {"ok": not conflicts, "states": merged,
                "conflicts": conflicts}


def independent_lanes(composition: Composition) -> list[Composition]:
    """Split a DAG into weakly connected components.

    A composition without explicit edges is a linear chain and is returned
    unchanged. Components are sorted by their smallest step index.
    """
    if not composition.edges:
        return [composition]
    n = len(composition.steps)
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in composition.edges:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    groups: dict[int, list[int]] = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    lanes = []
    for lane_index, root in enumerate(sorted(groups, key=lambda r: min(groups[r]))):
        ids = sorted(groups[root])
        index_of = {old: new for new, old in enumerate(ids)}
        steps = tuple(composition.steps[i] for i in ids)
        edges = tuple(
            (index_of[a], index_of[b])
            for a, b in composition.edges
            if a in index_of and b in index_of
        )
        lanes.append(Composition(
            name=f"{composition.name}:lane{lane_index}",
            steps=steps, edges=edges))
    return lanes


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
            return ParallelLaneResult(
                index, result.ok, result, "",
                snapshot=runner.executor.store.snapshot())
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
