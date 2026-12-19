"""Stage F: idiom->definition internal character retrieval (no encoder/LLM)."""
from __future__ import annotations

import json
import math
import pathlib
import re
import sys


ROOT = pathlib.Path(__file__).resolve().parent.parent
DICT = ROOT / "data/eval/clue/chid/idiomDict.json"


def grams(s):
    s = re.sub(r"[^\w\u4e00-\u9fff]", "", str(s))
    return {s[i:i + 2] for i in range(len(s) - 1)} | set(s)


def main():
    d = json.load(DICT.open(encoding="utf-8"))
    items = list(d.items())
    frozen = items[:100]
    all_ids = [idiom for idiom, _ in items]
    defs = [str(desc) for _, desc in items]
    df = {}
    for desc in defs:
        for g in grams(desc):
            df[g] = df.get(g, 0) + 1
    N = len(defs)
    def vec(desc):
        gs = grams(desc)
        return {g: math.log((N + 1) / (df.get(g, 0) + 1)) + 1 for g in gs}
    dvecs = [vec(desc) for desc in defs]
    top1 = top10 = exact_in_def = 0
    for idiom, truth in frozen:
        q = grams(idiom)
        # score only by idiom chars/bigrams in definition (no idiom identity leak)
        scores = []
        for i, dv in enumerate(dvecs):
            overlap = sum(dv.get(g, 0.0) for g in q)
            norm = math.sqrt(sum(v * v for v in dv.values())) + 1e-9
            scores.append(overlap / norm)
        order = sorted(range(N), key=lambda i: scores[i], reverse=True)
        rank = order.index(all_ids.index(idiom)) + 1
        top1 += int(rank == 1)
        top10 += int(rank <= 10)
        exact_in_def += int(idiom in str(truth))
    print(f"idiom retrieval frozen100: top1={top1}/100 top10={top10}/100 idiom_in_own_def={exact_in_def}/100")


if __name__ == "__main__":
    main()
