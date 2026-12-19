"""CLUE single-sentence classification: TNEWS / IFLYTEK internal head."""
from __future__ import annotations

import json
import pathlib
import sys

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = ROOT / "data/eval/clue"


def read(name, split, limit=None):
    rows = []
    with (BASE / name / f"{split}.json").open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            rows.append((r["sentence"], str(r["label"])))
            if limit and len(rows) >= limit:
                break
    return rows


def run(name, train_limit):
    tr = read(name, "train", train_limit)
    dev = read(name, "dev", 100)
    clf = make_pipeline(
        TfidfVectorizer(analyzer="char", ngram_range=(2, 3), max_features=20000, min_df=2),
        LogisticRegression(max_iter=1000, C=1.0,
                           class_weight="balanced"))
    clf.fit([x for x, _ in tr], [y for _, y in tr])
    pred = clf.predict([x for x, _ in dev])
    ok = sum(p == y for p, (_, y) in zip(pred, dev))
    print(f"{name} internal frozen dev100: {ok}/100 = {ok/100:.1%}", flush=True)


if __name__ == "__main__":
    run("tnews", 40000)
    run("iflytek", 20000)
