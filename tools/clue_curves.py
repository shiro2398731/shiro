"""Stage E: TNEWS/IFLYTEK internal TF-IDF learning curves + top confusions."""
from __future__ import annotations

import collections
import pathlib
import sys

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.clue_classify import read  # noqa: E402


def run(name):
    tr = read(name, "train", 60000)
    dev = read(name, "dev", 1100)
    val, frozen = dev[100:1100], dev[:100]
    print(name, "rows", len(tr), len(val), len(frozen), flush=True)
    best = None
    for n in (1000, 2000, 5000, 10000, len(tr)):
        clf = make_pipeline(
            TfidfVectorizer(analyzer="char", ngram_range=(1, 3), min_df=2,
                            max_features=40000, sublinear_tf=True),
            LogisticRegression(max_iter=1000, class_weight="balanced"))
        clf.fit([x for x, _ in tr[:n]], [y for _, y in tr[:n]])
        pred = clf.predict([x for x, _ in val])
        ok = sum(int(p == y) for p, (_, y) in zip(pred, val))
        acc = ok / len(val)
        print(f"{name} n<= {n} val={ok}/{len(val)}={acc:.1%}", flush=True)
        if best is None or acc > best[0]:
            best = (acc, n, clf)
    acc, n, clf = best
    pred = clf.predict([x for x, _ in frozen])
    print(f"{name} best n<={n} val={acc:.1%} frozen100={sum(int(p==y) for p,(_,y) in zip(pred,frozen))}/100", flush=True)
    cm = collections.Counter((y, p) for p, (_, y) in zip(clf.predict([x for x, _ in val]), val) if p != y)
    print(f"{name} top_confusions", cm.most_common(6), "errors", sum(cm.values()), flush=True)


if __name__ == "__main__":
    run("tnews")
    run("iflytek")
