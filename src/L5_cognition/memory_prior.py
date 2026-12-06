"""Decaying memory prior (2026-12-06).

Memory is information/processing, not an action button. A recalled path leaves
a decaying distribution over regions; the next prediction can use its top
candidate as a fallback. No reward for recalling, no forced use.
"""
from __future__ import annotations

from operator import itemgetter


class MemoryPrior:
    def __init__(self, decay: float = 0.85, floor: float = 0.01,
                 capacity: int = 64):
        self.decay = float(decay)
        self.floor = float(floor)
        self.capacity = int(capacity)
        self.weights: dict[int, float] = {}

    def step(self) -> None:
        out = {}
        for uid, w in self.weights.items():
            nw = float(w) * self.decay
            if nw > self.floor:
                out[int(uid)] = nw
        self.weights = out

    def update(self, recall) -> None:
        if recall is None:
            return
        path = list(getattr(recall, "path", []) or [])
        weights = list(getattr(recall, "weights", []) or [])
        for i, uid in enumerate(path[1:], start=1):
            try:
                u = int(uid)
                w = float(weights[i]) if i < len(weights) else 0.5
            except (TypeError, ValueError):
                continue
            if w <= 0:
                continue
            _old = self.weights.get(u, 0.0)
            if w > _old:
                self.weights[u] = w
        if len(self.weights) > self.capacity:
            keep = sorted(self.weights.items(), key=itemgetter(1),
                          reverse=True)[:self.capacity]
            self.weights = dict(keep)

    def update_graph(self, graph, current_uid) -> None:
        """Add transition prior p(next | current) from trace-graph edges."""
        if graph is None or current_uid is None:
            return
        try:
            cur = int(current_uid)
            neigh = graph.neighbors(cur)
        except (AttributeError, TypeError, ValueError):
            return
        for uid, w in neigh:
            try:
                u, v = int(uid), float(w)
            except (TypeError, ValueError):
                continue
            if v <= 0:
                continue
            _old = self.weights.get(u, 0.0)
            if v > _old:
                self.weights[u] = v

    def peak(self):
        if not self.weights:
            return None
        best_uid = None
        best_w = -1.0
        for uid, w in self.weights.items():
            if float(w) > best_w:
                best_uid = int(uid)
                best_w = float(w)
        return best_uid

    def hit(self, uid) -> bool:
        t = self.peak()
        try:
            return t is not None and int(uid) == int(t)
        except (TypeError, ValueError):
            return False
