"""Stage G: internal BM25 (char unigram+bigram) idiom->definition retrieval."""
from __future__ import annotations

import json
import math
import pathlib
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent.parent
DICT = ROOT / "data/eval/clue/chid/idiomDict.json"


def toks(s):
    s = str(s)
    return list(s) + [s[i:i + 2] for i in range(len(s) - 1)]


def main():
    items = list(json.load(DICT.open(encoding="utf-8")).items())
    docs = [Counter(toks(d)) for _, d in items]
    N = len(docs)
    df = {}
    for c in docs:
        for t in c: df[t] = df.get(t, 0) + 1
    avgdl = sum(sum(c.values()) for c in docs) / N
    top1 = top10 = 0
    for qi, (w, _) in enumerate(items[:100]):
        q = toks(w)
        scores = []
        for c in docs:
            dl = sum(c.values())
            s = 0.0
            for t in q:
                f = c.get(t, 0)
                if not f: continue
                idf = math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))
                s += idf * f * 2.5 / (f + 1.5 * (1 - 0.75 + 0.75 * dl / avgdl))
            scores.append(s)
        order = sorted(range(N), key=lambda i: scores[i], reverse=True)
        rank = order.index(qi) + 1
        top1 += rank == 1; top10 += rank <= 10
    print(f"BM25 idiom retrieval frozen100: top1={top1}/100 top10={top10}/100")


if __name__ == "__main__":
    main()
