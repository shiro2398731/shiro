"""Interpolated transition model over region uids (2026-12-06).

Standard Jelinek-Mercer interpolation between:
  p(next | prev, current)  (context counts)
  p(next | current)        (current-state counts)
  p(next)                  (global unigram)

No live process, no reward shaping, no forced action.
"""
from __future__ import annotations


class InterpolatedTransitionModel:
    def __init__(self, kappa: float = 5.0):
        self.kappa = float(kappa)
        self.ctx: dict[tuple[int, int], dict[int, int]] = {}
        self.cur: dict[int, dict[int, int]] = {}
        self.glob: dict[int, int] = {}

    def update(self, prev, current, nxt) -> None:
        try:
            p = None if prev is None else int(prev)
            c = int(current)
            z = int(nxt)
        except (TypeError, ValueError):
            return
        key = (p, c) if p is not None else (-1, c)
        self.ctx.setdefault(key, {})
        self.ctx[key][z] = self.ctx[key].get(z, 0) + 1
        self.cur.setdefault(c, {})
        self.cur[c][z] = self.cur[c].get(z, 0) + 1
        self.glob[z] = self.glob.get(z, 0) + 1

    @staticmethod
    def _norm(counts: dict[int, int]) -> dict[int, float]:
        total = 0
        for v in counts.values():
            total += int(v)
        if total <= 0:
            return {}
        out = {}
        for k, v in counts.items():
            out[int(k)] = float(v) / float(total)
        return out

    def predict(self, prev, current) -> dict[int, float]:
        try:
            c = int(current)
            p = None if prev is None else int(prev)
        except (TypeError, ValueError):
            return {}
        ctx_key = (p, c) if p is not None else (-1, c)
        ctx_counts = self.ctx.get(ctx_key, {})
        cur_counts = self.cur.get(c, {})
        n2 = sum(ctx_counts.values())
        n1 = sum(cur_counts.values())
        k = self.kappa
        lam2 = float(n2) / (float(n2) + k) if n2 > 0 else 0.0
        lam1 = (1.0 - lam2) * (float(n1) / (float(n1) + k)) if n1 > 0 else 0.0
        lam0 = 1.0 - lam2 - lam1
        p_ctx = self._norm(ctx_counts)
        p_cur = self._norm(cur_counts)
        p_glob = self._norm(self.glob)
        scores: dict[int, float] = {}
        for table, weight in ((p_ctx, lam2), (p_cur, lam1), (p_glob, lam0)):
            for z, q in table.items():
                scores[z] = scores.get(z, 0.0) + weight * float(q)
        return scores

    def best_next(self, prev, current):
        scores = self.predict(prev, current)
        if not scores:
            return None
        best = None
        best_q = -1.0
        for z, q in scores.items():
            if float(q) > best_q:
                best = int(z)
                best_q = float(q)
        return best
