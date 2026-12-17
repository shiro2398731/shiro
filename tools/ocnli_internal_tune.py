"""Tune HER internal NLI classifier on saved 330M encoder features.

Selection uses dev101-1100 only; frozen100 is printed for audit.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.ocnli_train import DEV, LABEL2ID, load_jsonl  # noqa: E402
import json

z = np.load(ROOT / "data/eval/encoder330_feats.npz")
Xtr, Xall, ytr = z["Xtr"], z["Xdev"], z["ytr"]
dev = load_jsonl(DEV, 1100)
train_rows = [r for r in load_jsonl(ROOT / "data/eval/ocnli_train.json", 6000)
              if r.get("label") in LABEL2ID]
# ytr already aligned; train rows only used for count/assert
assert len(ytr) == Xtr.shape[0]
dev_valid = [(100 + i, r) for i, r in enumerate(dev[100:1100])
             if r.get("label") in LABEL2ID]
frozen_valid = [(i, r) for i, r in enumerate(dev[:100])
                if r.get("label") in LABEL2ID]


def score(clf, idx, data):
    X = data[[i for i, _ in idx]]
    y = np.asarray([LABEL2ID[r["label"]] for _, r in idx])
    pred = clf.predict(X)
    return int((pred == y).sum()), len(y)


models = []
for C in (0.03, 0.1, 0.3, 1.0, 3.0, 10.0):
    models.append((f"logreg C={C}", make_pipeline(
        StandardScaler(), LogisticRegression(C=C, max_iter=2000))))
for hidden in ((128,), (256,), (512,), (256, 128)):
    for alpha in (1e-4, 1e-3, 1e-2):
        models.append((f"mlp {hidden} a={alpha}", make_pipeline(
            StandardScaler(), MLPClassifier(hidden_layer_sizes=hidden,
                alpha=alpha, max_iter=60, random_state=42, early_stopping=False))))
best = None
for name, clf in models:
    clf.fit(Xtr, ytr)
    ok, n = score(clf, dev_valid, Xall)
    fok, fn = score(clf, frozen_valid, Xall)
    print(f"{name:30s} dev {ok}/{n}={ok/n:.1%} frozen {fok}/{fn}={fok/fn:.1%}",
          flush=True)
    if best is None or ok > best[0]:
        best = (ok, fok, name)
print("BEST_BY_DEV", best)
