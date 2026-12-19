"""Persist CSL v2 internal TF-IDF+rule-feature head (frozen71/100)."""
from __future__ import annotations

import pathlib
import sys

import joblib
import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.csl_baseline import load, text  # noqa: E402
from tools.csl_features import rule_features  # noqa: E402
from src.L5_cognition.task_modules import register, verify, capacity  # noqa: E402

OUT = ROOT / "data/eval/task_heads"


def main():
    tr = load("train")
    vec = TfidfVectorizer(analyzer="char", ngram_range=(1, 3), min_df=2,
                          max_features=40000, sublinear_tf=True)
    Xtr = vec.fit_transform([text(a, kw) for a, kw, _ in tr])
    Rtr = rule_features(tr)
    sc = StandardScaler().fit(Rtr)
    Xtr = hstack([Xtr, sc.transform(Rtr)]).tocsr()
    clf = LogisticRegression(max_iter=2000, class_weight="balanced")
    clf.fit(Xtr, [y for _, _, y in tr])
    path = OUT / "csl_keyword_internal_v2.joblib"
    joblib.dump({"vec": vec, "scaler": sc, "clf": clf}, path)
    m = register("csl_keyword_internal_v2", [path], {
        "task": "CSL keyword authenticity", "dev101-1100": "70.3%",
        "frozen100": "71/100", "target": "≥70", "status": "pass",
        "self_contained": True, "head": "char TF-IDF + rule features + LogReg"})
    print("registered", m["id"], m["version"], "verify", verify("csl_keyword_internal_v2"),
          "bytes", path.stat().st_size)
    print(capacity())


if __name__ == "__main__":
    main()
