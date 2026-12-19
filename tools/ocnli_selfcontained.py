"""Self-contained OCNLI student: raw text TF-IDF + internal linear classifier (no encoder)."""
from __future__ import annotations

import json
import pathlib
import sys

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data/eval/ocnli_train.json"
DEV = ROOT / "data/eval/ocnli_dev.json"
LABELS = {"entailment": 0, "neutral": 1, "contradiction": 2}


def load(path, limit=None):
    rows = []
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("label") in LABELS:
                rows.append((r["sentence1"] + " [SEP] " + r["sentence2"], LABELS[r["label"]]))
                if limit and len(rows) >= limit:
                    break
    return rows


def main():
    tr = load(DATA)
    dev = load(DEV, 1100)
    frozen = dev[:100]
    clf = make_pipeline(
        TfidfVectorizer(analyzer="char", ngram_range=(1, 3), max_features=40000,
                        min_df=2, sublinear_tf=True),
        LogisticRegression(max_iter=1000, class_weight="balanced"))
    clf.fit([x for x, _ in tr], [y for _, y in tr])
    for name, rows in (("dev101-1100", dev[100:1100]), ("frozen100", frozen)):
        pred = clf.predict([x for x, _ in rows])
        ok = sum(int(p == y) for p, (_, y) in zip(pred, rows))
        print(f"OCNLI self-contained student {name}: {ok}/{len(rows)} = {ok/len(rows):.1%}",
              flush=True)


if __name__ == "__main__":
    main()
