"""Stage F: evaluate several internal idiom->definition lexical scorers."""
from __future__ import annotations

import json
import math
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DICT = ROOT / "data/eval/clue/chid/idiomDict.json"


def ngrams(s, n):
    s = re.sub(r"[^\w\u4e00-\u9fff]", "", str(s))
    return [s[i:i + n] for i in range(len(s) - n + 1)]


def main():
    items = list(json.load(DICT.open(encoding="utf-8")).items())
    N = len(items)
    texts = [str(d) for _, d in items]
    for mode, nlist in (("uni", (1,)), ("bi", (2,)), ("uni+bi", (1, 2))):
        df = {}
        grams = []
        for desc in texts:
            gs = set(g for n in nlist for g in ngrams(desc, n))
            grams.append(gs)
            for g in gs: df[g] = df.get(g, 0) + 1
        idf = {g: math.log((N + 1) / (v + 1)) + 1 for g, v in df.items()}
        vecs = [{g: idf[g] for g in gs} for gs in grams]
        norms = [math.sqrt(sum(v * v for v in d.values())) + 1e-9 for d in vecs]
        top1 = top10 = 0
        for idiom, _ in items[:100]:
            q = set(g for n in nlist for g in ngrams(idiom, n))
            scores = [sum(d.get(g, 0.0) for g in q) / norm for d, norm in zip(vecs, norms)]
            order = sorted(range(N), key=lambda i: scores[i], reverse=True)
            rank = order.index(items.index((idiom, dict(items)[idiom]))) + 1
            top1 += rank == 1; top10 += rank <= 10
        print(mode, "top1", top1, "top10", top10, flush=True)


if __name__ == "__main__":
    main()
