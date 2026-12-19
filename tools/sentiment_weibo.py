"""weibo_senti_100k internal sentiment classifier; deterministic frozen split."""
from __future__ import annotations

import csv
import pathlib
import random
import sys

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSV = ROOT / "data/eval/sentiment/weibo_senti.csv"


def main():
    rows = []
    with CSV.open(encoding="utf-8-sig", errors="ignore") as fh:
        for r in csv.DictReader(fh):
            rows.append((r["review"], int(r["label"])))
    random.Random(42).shuffle(rows)
    n = len(rows)
    frozen = rows[:n // 10][:100]
    dev = rows[n // 10:n // 10 + n // 10]
    train = rows[2 * (n // 10):]
    clf = make_pipeline(
        TfidfVectorizer(analyzer="char", ngram_range=(2, 3), max_features=30000,
                        min_df=3, sublinear_tf=True),
        LogisticRegression(max_iter=1000, class_weight="balanced"))
    clf.fit([x for x, _ in train], [y for _, y in train])
    for name, subset in (("dev", dev), ("frozen100", frozen)):
        pred = clf.predict([x for x, _ in subset])
        ok = sum(int(p == y) for p, (_, y) in zip(pred, subset))
        print(f"weibo_senti {name}: {ok}/{len(subset)} = {ok/len(subset):.1%}")


if __name__ == "__main__":
    main()
