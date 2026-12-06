"""Second-order transition model with Jelinek-Mercer backoff (2026-12-06).

p(next | prev2, prev1, current) interpolated with p(next | prev1, current),
p(next | current), and a global unigram. Standard backoff; no reward shaping.
"""
from __future__ import annotations


class SecondOrderTransitionModel:
    def __init__(self, kappa: float = 5.0):
        self.kappa = float(kappa)
        self.c3: dict[tuple[int, int, int], dict[int, int]] = {}
        self.c2: dict[tuple[int, int], dict[int, int]] = {}
        self.c1: dict[int, dict[int, int]] = {}
        self.glob: dict[int, int] = {}

    def update(self, prev2, prev1, current, nxt) -> None:
        try:
            p2 = None if prev2 is None else int(prev2)
            p1 = None if prev1 is None else int(prev1)
            c = int(current)
            z = int(nxt)
        except (TypeError, ValueError):
            return
        k3 = (p2 if p2 is not None else -2,
              p1 if p1 is not None else -1, c)
        self.c3.setdefault(k3, {})
        self.c3[k3][z] = self.c3[k3].get(z, 0) + 1
        k2 = (p1 if p1 is not None else -1, c)
        self.c2.setdefault(k2, {})
        self.c2[k2][z] = self.c2[k2].get(z, 0) + 1
        self.c1.setdefault(c, {})
        self.c1[c][z] = self.c1[c].get(z, 0) + 1
        self.glob[z] = self.glob.get(z, 0) + 1

    @staticmethod
    def _norm(d):
        total = 0
        for v in d.values():
            total += int(v)
        if total <= 0:
            return {}
        return {int(k): float(v) / float(total) for k, v in d.items()}

    def predict(self, prev2, prev1, current):
        try:
            p2 = None if prev2 is None else int(prev2)
            p1 = None if prev1 is None else int(prev1)
            c = int(current)
        except (TypeError, ValueError):
            return {}
        k3 = (p2 if p2 is not None else -2,
              p1 if p1 is not None else -1, c)
        k2 = (p1 if p1 is not None else -1, c)
        d3 = self.c3.get(k3, {})
        d2 = self.c2.get(k2, {})
        d1 = self.c1.get(c, {})
        n3, n2, n1 = sum(d3.values()), sum(d2.values()), sum(d1.values())
        k = self.kappa
        l3 = float(n3) / (n3 + k) if n3 else 0.0
        l2 = (1.0 - l3) * float(n2) / (n2 + k) if n2 else 0.0
        l1 = (1.0 - l3 - l2) * float(n1) / (n1 + k) if n1 else 0.0
        l0 = 1.0 - l3 - l2 - l1
        p3, p2d = self._norm(d3), self._norm(d2)
        p1d, p0 = self._norm(d1), self._norm(self.glob)
        out = {}
        for table, weight in ((p3, l3), (p2d, l2), (p1d, l1), (p0, l0)):
            for z, q in table.items():
                out[z] = out.get(z, 0.0) + weight * q
        return out

    def best_next(self, prev2, prev1, current):
        scores = self.predict(prev2, prev1, current)
        if not scores:
            return None
        best, best_q = None, -1.0
        for z, q in scores.items():
            if q > best_q:
                best, best_q = int(z), float(q)
        return best
