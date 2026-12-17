"""Per-class report for the internal classifier on 1.3B encoder states."""
from __future__ import annotations

import pathlib
import sys

import numpy as np
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.ocnli_train import DEV, LABEL2ID, LABELS, load_jsonl  # noqa: E402

z = np.load(ROOT / "data/eval/encoder1b_feats.npz")
Xtr, Xall, ytr = z["Xtr"], z["Xdev"], z["ytr"]
clf = make_pipeline(StandardScaler(), MLPClassifier(
    hidden_layer_sizes=(512,), max_iter=60, random_state=42))
clf.fit(Xtr, ytr)
for name, subset, X in (("dev101-1100", load_jsonl(DEV, 1100)[100:1100], Xall[100:1100]),
                        ("frozen100", load_jsonl(DEV, 100), Xall[:100])):
    valid = [(i, r) for i, r in enumerate(subset)
             if r.get("label") in LABEL2ID]
    pred = clf.predict(X[[i for i, _ in valid]])
    per = {k: [0, 0] for k in LABELS}
    correct = 0
    for p, (_, r) in zip(pred, valid):
        gold = LABEL2ID[r["label"]]
        per[r["label"]][1] += 1
        if int(p) == gold:
            correct += 1
            per[r["label"]][0] += 1
    print(f"{name}: {correct}/{len(valid)} = {correct/len(valid):.1%}")
    print(per)
