"""WSC: feature-space augmentation for small train; validation split selects strength."""
from __future__ import annotations

import pathlib
import sys

import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = pathlib.Path(__file__).resolve().parent.parent
z = np.load(ROOT / "data/eval/wsc_span_feats.npz")
X, Xf, y, yf = z["Xtr"], z["Xdev"], z["ytr"], z["ydev"]
Xtr, Xva, ytr, yva = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
rng = np.random.default_rng(42)
best = None
for noise in (0.0, 0.01, 0.03, 0.05, 0.1):
    Xs, ys = [Xtr], [ytr]
    if noise > 0:
        for _ in range(4):
            Xs.append(Xtr + rng.normal(0, noise, Xtr.shape).astype(np.float32))
            ys.append(ytr)
    Xa, ya = np.vstack(Xs), np.concatenate(ys)
    clf = make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(128,),
                                                        max_iter=80, random_state=42))
    clf.fit(Xa, ya)
    va = (clf.predict(Xva) == yva).mean()
    print("noise", noise, "val", round(float(va), 3), flush=True)
    if best is None or va > best[0]:
        best = (va, noise, Xa, ya)
print("BEST_NOISE", best[1], "val", best[0])
# train full train with chosen noise copies
Xs, ys = [X], [y]
if best[1] > 0:
    for _ in range(4):
        Xs.append(X + rng.normal(0, best[1], X.shape).astype(np.float32))
        ys.append(y)
clf = make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(128,),
                                                    max_iter=80, random_state=42))
clf.fit(np.vstack(Xs), np.concatenate(ys))
print("frozen dev100", int((clf.predict(Xf) == yf).sum()), "/100")
