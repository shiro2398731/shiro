"""WSC: choose internal classifier by 5-fold CV on train, then audit frozen dev100 once."""
from __future__ import annotations

import pathlib
import sys

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

ROOT = pathlib.Path(__file__).resolve().parent.parent
z = np.load(ROOT / "data/eval/wsc_span_feats.npz")
Xtr, Xdev, ytr, ydev = z["Xtr"], z["Xdev"], z["ytr"], z["ydev"]
cv = StratifiedKFold(5, shuffle=True, random_state=42)
models = []
for C in (0.01, 0.1, 1.0, 10.0):
    models.append((f"logreg C={C}", make_pipeline(
        StandardScaler(), LogisticRegression(C=C, max_iter=2000))))
for h in ((32,), (64,), (128,)):
    for alpha in (1e-4, 1e-2, 0.1, 1.0):
        models.append((f"mlp {h} a={alpha}", make_pipeline(
            StandardScaler(), MLPClassifier(hidden_layer_sizes=h, alpha=alpha,
                max_iter=200, random_state=42))))
for C in (0.1, 1.0, 10.0):
    for gamma in ("scale", 1e-4, 1e-3):
        models.append((f"svc C={C} g={gamma}", make_pipeline(
            StandardScaler(), SVC(C=C, gamma=gamma, probability=False))))
best = None
for name, clf in models:
    sc = cross_val_score(clf, Xtr, ytr, cv=cv, scoring="accuracy").mean()
    print(f"{name:24s} cv={sc:.3f}", flush=True)
    if best is None or sc > best[0]:
        best = (sc, name, clf)
print("BEST_CV", best[0], best[1])
best[2].fit(Xtr, ytr)
p = best[2].predict(Xdev)
print(f"frozen dev100: {(p==ydev).sum()}/{len(ydev)}={(p==ydev).mean():.1%}")
