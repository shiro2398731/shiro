"""THUCNews internal char-TFIDF topic classifier (partial train file); deterministic split."""
from __future__ import annotations

import pathlib
import random
import sys

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILE = ROOT / "data/eval/news/cnews.train.txt"


def main():
    rows = []
    with FILE.open(encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            p = line.rstrip("\n").split("\t", 1)
            if len(p) == 2:
                rows.append((p[1], p[0]))
    print("rows", len(rows), flush=True)
    random.Random(42).shuffle(rows)
    frozen = rows[:100]
    dev = rows[100:200]
    train = rows[200:]
    clf = make_pipeline(
        TfidfVectorizer(analyzer="char", ngram_range=(2, 4), max_features=30000,
                        min_df=2, sublinear_tf=True),
        LogisticRegression(max_iter=1000, class_weight="balanced"))
    clf.fit([x for x, _ in train], [y for _, y in train])
    for name, subset in (("dev", dev), ("frozen100", frozen)):
        pred = clf.predict([x for x, _ in subset])
        ok = sum(int(p == y) for p, (_, y) in zip(pred, subset))
        print(f"THUCNews {name}: {ok}/{len(subset)} = {ok/len(subset):.1%}")


if __name__ == "__main__":
    main()
