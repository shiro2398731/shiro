"""CHID: internal char TF-IDF candidate classifier trained on train blanks."""
from __future__ import annotations

import json
import pathlib
import re
import sys

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHID = ROOT / "data/eval/clue/chid"
PLACE = re.compile(r"#idiom\d+#")


def load(split, limit):
    rows = [json.loads(l) for l in (CHID / f"{split}.json").open(encoding="utf-8") if l.strip()]
    ans = json.load((CHID / f"{split}_answer.json").open(encoding="utf-8"))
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


def texts(ctx, cands, defs):
    out = []
    for c in cands:
        out.append(PLACE.sub("□", ctx) + " " + c + " " + defs.get(c, ""))
    return out


def main():
    defs = json.load((CHID / "idiomDict.json").open(encoding="utf-8"))
    tr = load("train", 3000)
    te = load("dev", 100)
    vec = TfidfVectorizer(analyzer="char", ngram_range=(1, 3), max_features=30000, sublinear_tf=True)
    X, y = [], []
    for ctx, cands, gold in tr:
        ts = texts(ctx, cands, defs)
        X.extend(ts)
        y.extend([1 if i == gold else 0 for i in range(10)])
    clf = make_pipeline(vec, LogisticRegression(max_iter=2000, class_weight="balanced"))
    clf.fit(X, y)
    ok = 0
    for ctx, cands, gold in te:
        ts = texts(ctx, cands, defs)
        scores = clf.decision_function(ts)
        ok += int(int(scores.argmax()) == gold)
    print(f"CHID internal TF-IDF: frozen100 {ok}/100 = {ok/100:.1%}")


if __name__ == "__main__":
    main()
