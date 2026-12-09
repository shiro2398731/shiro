"""Learned expression memory (2026-12-09).

Tokens come only from heard utterances. There is no response table and no
prompt. EXPRESS samples a short token sequence from learned unigram/bigram
counts; it may be silent when there is no support.
"""
from __future__ import annotations

import re


def tokens(text: str) -> list[str]:
    return re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", (text or "").strip())


class LanguageLearner:
    def __init__(self):
        self.unigram: dict[str, int] = {}
        self.bigram: dict[str, dict[str, int]] = {}
        self.total = 0

    def hear(self, text: str) -> None:
        ts = tokens(text)
        if not ts:
            return
        for t in ts:
            self.unigram[t] = self.unigram.get(t, 0) + 1
            self.total += 1
        for a, b in zip(ts, ts[1:]):
            self.bigram.setdefault(a, {})
            self.bigram[a][b] = self.bigram[a].get(b, 0) + 1

    def has_support(self) -> bool:
        return self.total >= 2 and any(self.bigram.values())

    def _pick(self, counts: dict[str, int], rng) -> str | None:
        total = sum(int(v) for v in counts.values())
        if total <= 0:
            return None
        draw = rng.random() * total
        acc = 0.0
        for k, v in counts.items():
            acc += float(v)
            if draw <= acc:
                return str(k)
        return str(next(iter(counts)))

    def sample(self, rng, max_tokens: int = 4) -> str | None:
        if not self.has_support():
            return None
        first = self._pick(self.unigram, rng)
        if first is None:
            return None
        out = [first]
        cur = first
        for _ in range(max(0, max_tokens - 1)):
            nxt = self._pick(self.bigram.get(cur, {}), rng)
            if nxt is None:
                break
            out.append(nxt)
            cur = nxt
        return "".join(out)
