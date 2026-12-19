"""ChnSentiCorp hotel sentiment internal classifier; deterministic frozen split."""
from __future__ import annotations

import csv
import pathlib
import random
import sys

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSV = ROOT / "data/eval/sentiment/chnsenticorp.csv"


def main():
    rows = []
    with CSV.open(encoding="utf-8", errors="ignore") as fh:
        for r in csv.DictReader(fh):
            rows.append((r["review"], int(r["label"])))
    random.Random(42).shuffle(rows)
    n = len(rows)
    n_frozen = n // 10
    n_dev = n // 10
    frozen = rows[:n_frozen][:100]
    dev = rows[n_frozen:n_frozen + n_dev]
    train = rows[n_frozen + n_dev:]
    clf = make_pipeline(
        TfidfVectorizer(analyzer="char", ngram_range=(2, 4), max_features=30000,
                        min_df=2, sublinear_tf=True),
        LogisticRegression(max_iter=1000, class_weight="balanced"))
    clf.fit([x for x, _ in train], [y for _, y in train])
    for name, subset in (("dev", dev), ("frozen100", frozen)):
        pred = clf.predict([x for x, _ in subset])
        ok = sum(int(p == y) for p, (_, y) in zip(pred, subset))
        print(f"ChnSentiCorp {name}: {ok}/{len(subset)} = {ok/len(subset):.1%}")


if __name__ == "__main__":
    main()
