"""Successor representation over region uids (2026-12-06).

Standard TD successor representation:
  M[current] <- (1-alpha) M[current] + alpha (onehot(next) + gamma M[next])

Prediction: argmax over M[current]. No reward shaping, no forced action.
"""
from __future__ import annotations


class SuccessorRepresentation:
    def __init__(self, alpha: float = 0.1, gamma: float = 0.9):
        self.alpha = float(alpha)
        self.gamma = float(gamma)
        self.rows: dict[int, dict[int, float]] = {}

    def predict(self, current):
        if current is None:
            return None
        row = self.rows.get(int(current))
        if not row:
            return None
        best = None
        best_q = -1.0
        for z, q in row.items():
            if float(q) > best_q:
                best = int(z)
                best_q = float(q)
        return best

    def update(self, current, nxt) -> None:
        if current is None or nxt is None:
            return
        c, z = int(current), int(nxt)
        row = self.rows.setdefault(c, {})
        target: dict[int, float] = {z: 1.0}
        for u, q in self.rows.get(z, {}).items():
            target[int(u)] = target.get(int(u), 0.0) + self.gamma * float(q)
        for u in set(row) | set(target):
            old = float(row.get(u, 0.0))
            new = self.alpha * float(target.get(u, 0.0))
            row[int(u)] = (1.0 - self.alpha) * old + new
