"""Episodic k-nearest-neighbour predictor over region uids (2026-12-06).

Standard instance-based memory: exact current-region match, distance 0 when
the previous region also matches, weighted vote over the k most recent
matching transitions. No reward shaping, no forced action.
"""
from __future__ import annotations


class EpisodicKNN:
    def __init__(self, k: int = 8, window: int = 512):
        self.k = int(k)
        self.window = int(window)
        self.memory: list[tuple[int, int, int]] = []

    def update(self, prev, cur, nxt) -> None:
        if prev is None or cur is None or nxt is None:
            return
        self.memory.append((int(prev), int(cur), int(nxt)))
        if len(self.memory) > self.window:
            self.memory = self.memory[-self.window:]

    def predict(self, prev, cur):
        if cur is None or not self.memory:
            return None
        scored = []
        for i, (p, c, z) in enumerate(self.memory):
            if c != int(cur):
                continue
            d = 0 if (prev is not None and p == int(prev)) else 1
            scored.append((d, -(i + 1), int(z)))
        if not scored:
            return None
        scored.sort()
        votes: dict[int, float] = {}
        for d, neg_t, z in scored[:self.k]:
            votes[z] = votes.get(z, 0.0) + 1.0 / (1.0 + d)
        best = None
        best_q = -1.0
        for z, q in votes.items():
            if q > best_q:
                best = int(z)
                best_q = float(q)
        return best
