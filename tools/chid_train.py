"""CHID internal candidate ranker trained on train blanks (no LLM)."""
from __future__ import annotations

import collections
import json
import math
import pathlib
import re
import sys

import numpy as np
from sklearn.linear_model import LogisticRegression

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHID = ROOT / "data/eval/clue/chid"
PLACE = re.compile(r"#idiom\d+#")


def load(split):
    rows = [json.loads(l) for l in (CHID / f"{split}.json").open(encoding="utf-8") if l.strip()]
    ans = json.load((CHID / f"{split}_answer.json").open(encoding="utf-8"))
    return rows, ans


def examples(split, limit):
    rows, ans = load(split)
    out = []
    for r in rows:
        for content in r["content"]:
            for m in PLACE.finditer(content):
                key = m.group(0)
                if key not in ans:
                    continue
                out.append((content[max(0, m.start() - 120):m.end() + 120],
                            r["candidates"], ans[key]))
                if len(out) >= limit:
                    return out
    return out


def uni(s):
    return set(ch for ch in s if "\u4e00" <= ch <= "\u9fff")


def bi(s):
    s = PLACE.sub("", s)
    return {s[i:i + 2] for i in range(len(s) - 1)}


def feats(ctx, cand, definitions, counts):
    d = definitions.get(cand, "")
    c, dg = bi(ctx), bi(d)
    cu, du = uni(ctx), uni(d)
    cc, dd = uni(cand), uni(d)
    return [
        len(c & dg) / max(1, len(dg)),
        len(cu & du) / max(1, len(du)),
        len(cc & cu) / max(1, len(cc)),
        len(cc & dg) / max(1, len(cc)),
        len(d) / 50.0,
        math.log1p(counts[cand]),
        len(c & dd) / max(1, len(dd)),
        len(cu & dd) / max(1, len(dd)),
    ]


def main():
    definitions = json.load((CHID / "idiomDict.json").open(encoding="utf-8"))
    train = examples("train", 4000)
    counts = collections.Counter()
    for _, cands, gold in train:
        counts[cands[gold]] += 1
    X, y = [], []
    for ctx, cands, gold in train:
        for i, cand in enumerate(cands):
            X.append(feats(ctx, cand, definitions, counts))
            y.append(1 if i == gold else 0)
    X = np.asarray(X, dtype=np.float64)
    y = np.asarray(y)
    clf = LogisticRegression(max_iter=1000, class_weight="balanced")
    clf.fit(X, y)
    frozen = examples("dev", 100)
    ok = 0
    for ctx, cands, gold in frozen:
        scores = [clf.decision_function(np.asarray([feats(ctx, c, definitions, counts)]))[0]
                  for c in cands]
        ok += int(max(range(len(scores)), key=lambda i: scores[i]) == gold)
    print(f"CHID train {len(train)} internal ranker: frozen100 {ok}/{len(frozen)} = {ok/len(frozen):.1%}")


if __name__ == "__main__":
    main()
