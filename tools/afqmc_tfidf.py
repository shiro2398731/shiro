"""AFQMC internal char TF-IDF/linear representations, validation-guided."""
from __future__ import annotations

import pathlib
import sys

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.pipeline import make_pipeline

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.afqmc_train import read  # noqa: E402


def main():
    tr = read("train", 60000)
    dev = read("dev", 1100)
    val, frozen = dev[100:1100], dev[:100]
    best = None
    for n in (10000, len(tr)):
        for ngram in ((1, 3), (2, 4)):
            for kind in ("logreg", "svc"):
                clf = make_pipeline(
                    TfidfVectorizer(analyzer="char", ngram_range=ngram, max_features=40000,
                                    min_df=2, sublinear_tf=True),
                    LogisticRegression(max_iter=1000, class_weight="balanced") if kind == "logreg"
                    else LinearSVC(class_weight="balanced"))
                clf.fit([a + " [SEP] " + b for a, b, _ in tr[:n]], [y for _, _, y in tr[:n]])
                pred = clf.predict([a + " [SEP] " + b for a, b, _ in val])
                ok = sum(int(p == y) for p, (_, _, y) in zip(pred, val))
                acc = ok / len(val)
                print(f"n={n} ngram={ngram} {kind} val={ok}/{len(val)}={acc:.1%}", flush=True)
                if best is None or acc > best[0]:
                    best = (acc, n, ngram, kind, clf)
    acc, n, ngram, kind, clf = best
    pf = clf.predict([a + " [SEP] " + b for a, b, _ in frozen])
    ok = sum(int(p == y) for p, (_, _, y) in zip(pf, frozen))
    print(f"BEST n={n} ngram={ngram} {kind} val={acc:.1%} frozen100={ok}/100", flush=True)


if __name__ == "__main__":
    main()
