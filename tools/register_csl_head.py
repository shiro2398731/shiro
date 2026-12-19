"""Persist CSL keyword-authenticity internal TF-IDF head in task registry."""
from __future__ import annotations

import pathlib
import sys

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.task_modules import register, verify, capacity  # noqa: E402
from tools.csl_baseline import load, text  # noqa: E402

OUT = ROOT / "data/eval/task_heads"


def main():
    tr = load("train")
    clf = make_pipeline(
        TfidfVectorizer(analyzer="char", ngram_range=(1, 3), min_df=2,
                        max_features=40000, sublinear_tf=True),
        LogisticRegression(max_iter=1000, class_weight="balanced"))
    clf.fit([text(a, kw) for a, kw, _ in tr], [y for _, _, y in tr])
    path = OUT / "csl_keyword_internal_v1_tfidf_v1.joblib"
    joblib.dump(clf, path)
    m = register("csl_keyword_internal_v1", [path], {
        "task": "CSL keyword authenticity", "dev101-1100": "60.7%",
        "frozen100": "56/100", "target": "≥70", "status": "fail",
        "self_contained": True, "head": "char TF-IDF+LogReg"})
    print("registered", m["id"], m["version"], "verify", verify("csl_keyword_internal_v1"),
          "bytes", path.stat().st_size)
    print(capacity())


if __name__ == "__main__":
    main()
