"""Tune TNEWS/IFLYTEK internal TF-IDF linear heads using train-only validation."""
from __future__ import annotations

import json
import pathlib
import random
import sys

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, SGDClassifier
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


def run(name):
    tr = read(name, "train", 50000)
    frozen = read(name, "dev", 100)
    random.Random(42).shuffle(tr)
    n_va = max(100, len(tr) // 5)
    va, fit = tr[:n_va], tr[n_va:]
    best = None
    for ngram in ((1, 3), (2, 4)):
        for mindf in (2, 4):
            for kind in ("logreg", "sgd"):
                vec = TfidfVectorizer(analyzer="char", ngram_range=ngram,
                                     min_df=mindf, max_features=40000, sublinear_tf=True)
                if kind == "logreg":
                    clf = LogisticRegression(max_iter=1000, class_weight="balanced")
                else:
                    clf = SGDClassifier(loss="log_loss", max_iter=1000, class_weight="balanced", random_state=42)
                pipe = make_pipeline(vec, clf)
                pipe.fit([x for x, _ in fit], [y for _, y in fit])
                pred = pipe.predict([x for x, _ in va])
                acc = sum(p == y for p, (_, y) in zip(pred, va)) / len(va)
                print(name, ngram, mindf, kind, "val", round(acc, 3), flush=True)
                if best is None or acc > best[0]:
                    best = (acc, ngram, mindf, kind, pipe)
    print(name, "BEST_VAL", best[:4], flush=True)
    # refit winner on all train and audit frozen once
    vec = TfidfVectorizer(analyzer="char", ngram_range=best[1], min_df=best[2],
                          max_features=40000, sublinear_tf=True)
    clf = (LogisticRegression(max_iter=1000, class_weight="balanced") if best[3] == "logreg"
           else SGDClassifier(loss="log_loss", max_iter=1000, class_weight="balanced", random_state=42))
    pipe = make_pipeline(vec, clf)
    pipe.fit([x for x, _ in tr], [y for _, y in tr])
    pred = pipe.predict([x for x, _ in frozen])
    ok = sum(p == y for p, (_, y) in zip(pred, frozen))
    print(name, "FROZEN", ok, "/100", flush=True)


if __name__ == "__main__":
    run("tnews")
    run("iflytek")
