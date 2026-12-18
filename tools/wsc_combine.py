"""WSC: combine 330M and 1.3B span features + internal MLP."""
from __future__ import annotations

import pathlib
import sys

import numpy as np
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = pathlib.Path(__file__).resolve().parent.parent
a = np.load(ROOT / "data/eval/wsc_span_feats.npz")
b = np.load(ROOT / "data/eval/wsc_span1b_feats.npz")
Xtr = np.concatenate([a["Xtr"], b["Xtr"]], axis=1)
Xdev = np.concatenate([a["Xdev"], b["Xdev"]], axis=1)
ytr, ydev = a["ytr"], a["ydev"]
for kind, clf in (
        ("mlp128", make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(128,), max_iter=80, random_state=42))),
        ("mlp256", make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(256,), max_iter=80, random_state=42)))):
    clf.fit(Xtr, ytr)
    p = clf.predict(Xdev)
    print(kind, "train", f"{(clf.predict(Xtr)==ytr).mean():.1%}",
          "frozen", f"{(p==ydev).sum()}/{len(ydev)}={(p==ydev).mean():.1%}")
