"""Stage G: ensemble LCQMC transfer head + AFQMC TF-IDF head (validation-selected)."""
from __future__ import annotations

import pathlib
import sys

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.afqmc_train import read  # noqa: E402
from tools.lcqmc_train import features, read as lcqmc_read  # noqa: E402
from src.L5_cognition.task_modules import load  # noqa: E402


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -20, 20)))


def main():
    tr = read("train", 40000)
    dev = read("dev", 1100)
    val, frozen = dev[100:1100], dev[:100]
    # AFQMC internal TFIDF
    vec = TfidfVectorizer(analyzer="char", ngram_range=(1, 3), max_features=40000, min_df=2, sublinear_tf=True)
    Xtr = vec.fit_transform([a + " [SEP] " + b for a, b, _ in tr])
    clf = LogisticRegression(max_iter=1000, class_weight="balanced")
    clf.fit(Xtr, [y for _, _, y in tr])
    # LCQMC transfer head
    mod = load("lcqmc_internal_v1")
    z = np.load(pathlib.Path(mod["path"]) / "lcqmc_hash_logreg_v1.npz")
    W, b = z["W"], float(z["b"])
    def scores(rows):
        af = clf.predict_proba(vec.transform([a + " [SEP] " + bb for a, bb, _ in rows]))[:, 1]
        lc = np.asarray([sigmoid(float(W[features(a, bb)].sum() + b)) for a, bb, _ in rows])
        return af, lc
    afv, lcv = scores(val); yv = np.asarray([r[2] for r in val])
    candidates = []
    for a in np.linspace(0, 1, 11):
        pred = (a * afv + (1 - a) * lcv) > 0.5
        candidates.append((float((pred == yv).mean()), float(a)))
    best = max(candidates)
    print("best val ensemble", best, flush=True)
    af, lc = scores(frozen); yf = np.asarray([r[2] for r in frozen])
    w = best[1]
    print("frozen100", int((((w * af + (1 - w) * lc) > 0.5) == yf).sum()), "/100", flush=True)


if __name__ == "__main__":
    main()
