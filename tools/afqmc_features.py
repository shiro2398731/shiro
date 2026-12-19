"""Stage G: AFQMC internal TF-IDF + rule-feature classifier."""
from __future__ import annotations

import pathlib
import sys

import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.afqmc_train import read, grams  # noqa: E402


def feats(rows):
    out = []
    for a, b, _ in rows:
        ga, gb = grams(a), grams(b)
        inter = len(ga & gb)
        out.append([inter / max(1, len(ga | gb)), inter / max(1, len(gb)),
                    len(str(b)) / max(1, len(str(a))), abs(len(str(b)) - len(str(a))),
                    sum(ch in "不没未别无" for ch in str(b)),
                    int(set(ch for ch in str(a) if ch.isdigit()) == set(ch for ch in str(b) if ch.isdigit()))])
    return np.asarray(out, dtype=np.float32)


def main():
    tr = read("train", 40000)
    dev = read("dev", 1100)
    val, frozen = dev[100:1100], dev[:100]
    vec = TfidfVectorizer(analyzer="char", ngram_range=(1, 3), max_features=40000, min_df=2, sublinear_tf=True)
    Xtr = vec.fit_transform([a + " [SEP] " + b for a, b, _ in tr])
    Xva = vec.transform([a + " [SEP] " + b for a, b, _ in val])
    Xfr = vec.transform([a + " [SEP] " + b for a, b, _ in frozen])
    Rtr, Rva, Rfr = feats(tr), feats(val), feats(frozen)
    sc = StandardScaler().fit(Rtr)
    Xtr = hstack([Xtr, sc.transform(Rtr)]).tocsr()
    Xva = hstack([Xva, sc.transform(Rva)]).tocsr()
    Xfr = hstack([Xfr, sc.transform(Rfr)]).tocsr()
    clf = LogisticRegression(max_iter=2000, class_weight="balanced")
    clf.fit(Xtr, [y for _, _, y in tr])
    for name, X, rows in (("val", Xva, val), ("frozen", Xfr, frozen)):
        p = clf.predict(X)
        ok = sum(int(a == y) for a, (_, _, y) in zip(p, rows))
        print(f"AFQMC TFIDF+rules {name} {ok}/{len(rows)}={ok/len(rows):.1%}", flush=True)


if __name__ == "__main__":
    main()
