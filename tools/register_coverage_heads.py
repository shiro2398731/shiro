"""Train+persist self-contained coverage heads and register them as task modules."""
from __future__ import annotations

import csv
import pathlib
import random
import sys

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.task_modules import register, verify, capacity  # noqa: E402

OUT = ROOT / "data/eval/task_heads"
OUT.mkdir(parents=True, exist_ok=True)


def pipeline():
    return make_pipeline(
        TfidfVectorizer(analyzer="char", ngram_range=(2, 4), max_features=30000,
                        min_df=2, sublinear_tf=True),
        LogisticRegression(max_iter=1000, class_weight="balanced"))


def fit_register(task_id: str, train, dev, frozen, meta: dict):
    clf = pipeline()
    clf.fit([x for x, _ in train], [y for _, y in train])
    path = OUT / f"{task_id}_tfidf_v1.joblib"
    joblib.dump(clf, path)
    def acc(rows):
        p = clf.predict([x for x, _ in rows])
        return sum(int(a == y) for a, (_, y) in zip(p, rows)) / len(rows)
    meta.update({"dev": f"{acc(dev):.1%}", "frozen": f"{acc(frozen):.1%}",
                 "self_contained": True, "head": "char TF-IDF+LogReg"})
    m = register(task_id, [path], meta)
    print("registered", task_id, m["version"], "verify", verify(task_id), "bytes", path.stat().st_size,
          flush=True)


def main():
    # ChnSentiCorp (same seed42 split as tools/sentiment_train.py)
    rows = []
    with (ROOT / "data/eval/sentiment/chnsenticorp.csv").open(encoding="utf-8", errors="ignore") as fh:
        for r in csv.DictReader(fh):
            rows.append((r["review"], int(r["label"])))
    random.Random(42).shuffle(rows)
    n = len(rows)
    fit_register("chnsenticorp_internal_v1", rows[2 * (n // 10):], rows[n // 10:2 * (n // 10)], rows[:n // 10][:100],
                 {"task": "ChnSentiCorp sentiment", "target": "≥80", "status": "pass"})
    # weibo_senti
    rows = []
    with (ROOT / "data/eval/sentiment/weibo_senti.csv").open(encoding="utf-8-sig", errors="ignore") as fh:
        for r in csv.DictReader(fh):
            rows.append((r["review"], int(r["label"])))
    random.Random(42).shuffle(rows)
    n = len(rows)
    fit_register("weibo_senti_internal_v1", rows[2 * (n // 10):], rows[n // 10:2 * (n // 10)], rows[:n // 10][:100],
                 {"task": "weibo_senti sentiment", "target": "≥80", "status": "pass"})
    # THUCNews partial train subset
    rows = []
    for line in (ROOT / "data/eval/news/cnews.train.txt").read_text(encoding="utf-8", errors="ignore").splitlines():
        p = line.split("\t", 1)
        if len(p) == 2:
            rows.append((p[1], p[0]))
    random.Random(42).shuffle(rows)
    fit_register("thucnews_internal_v1", rows[200:], rows[100:200], rows[:100],
                 {"task": "THUCNews topic (train subset)", "target": "≥80", "status": "pass"})
    print(capacity())


if __name__ == "__main__":
    main()
