"""Stage F non-supervised-coverage baseline: CSL keyword authenticity (binary).

CSL task: given abstract + candidate keyword list, decide whether ALL keywords
are genuine (label 1) or fake (label 0). Rule overlap baseline + internal
char TF-IDF classifier trained from train; frozen dev first100 audited once.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSL = ROOT / "data/eval/clue/csl"


def load(name, limit=None):
    rows = []
    with (CSL / f"{name}.json").open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            rows.append((r["abst"], r["keyword"], int(r["label"])))
            if limit and len(rows) >= limit:
                break
    return rows


def chars(s):
    return set(re.sub(r"[^\w\u4e00-\u9fff]", "", str(s)))


def overlap_feature(a, kw):
    ab = chars(a)
    vals = [len(chars(k) & ab) / max(1, len(chars(k))) for k in kw]
    return min(vals) if vals else 0.0


def text(a, kw):
    return a + " [SEP] " + " | ".join(kw)


def main():
    tr = load("train")
    dev = load("dev", 1100)
    val, frozen = dev[100:1100], dev[:100]
    print("rows", len(tr), len(val), len(frozen), flush=True)
    # rule baseline: threshold chosen on val 100-1100 only
    sv = [overlap_feature(a, kw) for a, kw, _ in val]
    yv = [y for _, _, y in val]
    best = (-1, 0)
    for th in [i / 100 for i in range(101)]:
        acc = sum(int((s >= th) == bool(y)) for s, y in zip(sv, yv)) / len(val)
        if acc > best[0]:
            best = (acc, th)
    print(f"rule overlap val best={best[0]:.1%} threshold={best[1]:.2f}", flush=True)
    sf = [overlap_feature(a, kw) for a, kw, _ in frozen]
    yf = [y for _, _, y in frozen]
    ok = sum(int((s >= best[1]) == bool(y)) for s, y in zip(sf, yf))
    print(f"rule overlap frozen100={ok}/100", flush=True)
    # internal TF-IDF classifier
    clf = make_pipeline(
        TfidfVectorizer(analyzer="char", ngram_range=(1, 3), min_df=2,
                        max_features=40000, sublinear_tf=True),
        LogisticRegression(max_iter=1000, class_weight="balanced"))
    clf.fit([text(a, kw) for a, kw, _ in tr], [y for _, _, y in tr])
    for name, rows in (("val", val), ("frozen", frozen)):
        p = clf.predict([text(a, kw) for a, kw, _ in rows])
        ok = sum(int(x == y) for x, (_, _, y) in zip(p, rows))
        print(f"internal TF-IDF {name}={ok}/{len(rows)}={ok/len(rows):.1%}", flush=True)


if __name__ == "__main__":
    main()
