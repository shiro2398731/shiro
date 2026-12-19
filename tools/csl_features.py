"""CSL keyword authenticity: internal TF-IDF + rule-feature union classifier."""
from __future__ import annotations

import pathlib
import sys

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from sklearn.pipeline import FeatureUnion

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.csl_baseline import load, text, overlap_feature  # noqa: E402


def rule_features(rows):
    out = []
    for a, kw, y in rows:
        ov = [overlap_feature(a, [k]) for k in kw]
        out.append([min(ov), sum(ov) / max(1, len(ov)), max(ov), len(kw),
                    len(str(a)), sum(len(str(k)) for k in kw) / max(1, len(kw)),
                    sum(str(a).count(str(k)) for k in kw)])
    return np.asarray(out, dtype=np.float32)


def main():
    tr = load("train")
    dev = load("dev", 1100)
    val, frozen = dev[100:1100], dev[:100]
    # Wrap features in a Pipeline so fit/predict can take (abst, keywords) rows.
    class Feat:
        def get_params(self, deep=True): return {}
        def set_params(self, **kw): return self
        def fit(self, X, y=None): return self
        def transform(self, X):
            return X
    # custom pipeline: first transform texts to TF-IDF, and rule features from original rows
    vec = TfidfVectorizer(analyzer="char", ngram_range=(1, 3), min_df=2,
                          max_features=40000, sublinear_tf=True)
    Xtr_text = [text(a, kw) for a, kw, _ in tr]
    Xva_text = [text(a, kw) for a, kw, _ in val]
    Xfr_text = [text(a, kw) for a, kw, _ in frozen]
    Xtr = vec.fit_transform(Xtr_text)
    Xva = vec.transform(Xva_text)
    Xfr = vec.transform(Xfr_text)
    from scipy.sparse import hstack
    Rtr = rule_features(tr); Rva = rule_features(val); Rfr = rule_features(frozen)
    sc = StandardScaler().fit(Rtr)
    Xtr = hstack([Xtr, sc.transform(Rtr)]).tocsr()
    Xva = hstack([Xva, sc.transform(Rva)]).tocsr()
    Xfr = hstack([Xfr, sc.transform(Rfr)]).tocsr()
    clf = LogisticRegression(max_iter=2000, class_weight="balanced")
    clf.fit(Xtr, [y for _, _, y in tr])
    for name, X, rows in (("val", Xva, val), ("frozen", Xfr, frozen)):
        p = clf.predict(X)
        ok = sum(int(a == y) for a, (_, _, y) in zip(p, rows))
        print(f"CSL TFIDF+rules {name}={ok}/{len(rows)}={ok/len(rows):.1%}", flush=True)


if __name__ == "__main__":
    main()
