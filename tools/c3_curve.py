"""Stage E: C3 internal TF-IDF multiple-choice learning curve + error stats."""
from __future__ import annotations

import collections
import pathlib
import sys

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

ROOT = pathlib.Path(__file__).resolve().parent.parent
C3 = ROOT / "data/eval/clue/c3"


def load(split, limit=None):
    import json
    data = json.load((C3 / f"{split}.json").open(encoding="utf-8"))
    out = []
    for item in data:
        dialog, qas = item[0], item[1]
        ctx = "\n".join(dialog) if isinstance(dialog, list) else str(dialog)
        for q in qas:
            out.append((ctx, q["question"], q["choice"], q["answer"]))
            if limit and len(out) >= limit:
                return out
    return out


def text(ctx, q, c):
    return f"{ctx}\n问题：{q}\n选项：{c}"


def main():
    tr = load("d-train", 5000)
    dev = load("d-dev", 10000)
    frozen, val = dev[:100], dev[100:600]
    print("rows", len(tr), len(val), len(frozen), flush=True)
    best = None
    for n in (100, 300, 600, 1000, 1500, len(tr)):
        tx, ty = [], []
        for ctx, q, choices, ans in tr[:n]:
            for c in choices:
                tx.append(text(ctx, q, c)); ty.append(1 if c == ans else 0)
        clf = make_pipeline(TfidfVectorizer(analyzer="char", ngram_range=(1, 3),
                                             max_features=30000, min_df=2, sublinear_tf=True),
                            LogisticRegression(max_iter=2000, class_weight="balanced"))
        clf.fit(tx, ty)
        for name, subset in (("val", val), ("frozen", frozen)):
            if name == "frozen" and n != len(tr):
                continue
            ok = 0
            for ctx, q, choices, ans in subset:
                sc = clf.decision_function([text(ctx, q, c) for c in choices])
                ok += int(choices[int(np.argmax(sc))] == ans)
            print(f"n_q={n} {name}={ok}/{len(subset)}={ok/len(subset):.1%}", flush=True)
            if name == "val":
                if best is None or ok / len(subset) > best[0]:
                    best = (ok / len(subset), n)
    print("best", best, flush=True)
    # error stats on val using full-train model
    wrong = []
    for ctx, q, choices, ans in val:
        sc = clf.decision_function([text(ctx, q, c) for c in choices])
        pred = choices[int(np.argmax(sc))]
        if pred != ans:
            wrong.append((len(choices), ans, pred))
    print("val_errors", len(wrong), "by_nchoices", dict(collections.Counter(w[0] for w in wrong)),
          "top_confusions", collections.Counter((w[1], w[2]) for w in wrong).most_common(8), flush=True)


if __name__ == "__main__":
    main()
