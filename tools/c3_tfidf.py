"""C3 multiple-choice internal TF-IDF candidate classifier (train only)."""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

ROOT = pathlib.Path(__file__).resolve().parent.parent
C3 = ROOT / "data/eval/clue/c3"


def load(split, limit):
    data = json.load((C3 / f"{split}.json").open(encoding="utf-8"))
    out = []
    for item in data:
        dialog, qas, qid = item[0], item[1], item[2]
        ctx = "\n".join(dialog) if isinstance(dialog, list) else str(dialog)
        for q in qas:
            out.append((ctx, q["question"], q["choice"], q["answer"]))
            if len(out) >= limit:
                return out
    return out


def text(ctx, q, c):
    return f"{ctx}\n问题：{q}\n选项：{c}"


def main():
    tr = load("d-train", 1500)
    te = load("d-dev", 100)
    tx, ty = [], []
    for ctx, q, choices, ans in tr:
        for c in choices:
            tx.append(text(ctx, q, c))
            ty.append(1 if c == ans else 0)
    clf = make_pipeline(
        TfidfVectorizer(analyzer="char", ngram_range=(1, 3), max_features=30000,
                        min_df=2, sublinear_tf=True),
        LogisticRegression(max_iter=2000, class_weight="balanced"))
    clf.fit(tx, ty)
    ok = 0
    for ctx, q, choices, ans in te:
        scores = clf.decision_function([text(ctx, q, c) for c in choices])
        ok += int(choices[int(np.argmax(scores))] == ans)
    print(f"C3 internal TF-IDF: frozen100 {ok}/100 = {ok/100:.1%}")


if __name__ == "__main__":
    main()
