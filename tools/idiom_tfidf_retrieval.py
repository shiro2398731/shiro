"""Stage G: internal char-TF-IDF cosine idiom retrieval alternative."""
from __future__ import annotations

import json
import pathlib
import sys

from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = pathlib.Path(__file__).resolve().parent.parent
DICT = ROOT / "data/eval/clue/chid/idiomDict.json"


def main():
    items = list(json.load(DICT.open(encoding="utf-8")).items())
    defs = [str(d) for _, d in items]
    queries = [w for w, _ in items[:100]]
    for ng in ((1, 1), (1, 2), (2, 2)):
        vec = TfidfVectorizer(analyzer="char", ngram_range=ng, min_df=1, sublinear_tf=True)
        E = vec.fit_transform(defs)
        Q = vec.transform(queries)
        S = (Q @ E.T).toarray()
        top1 = top10 = 0
        for i in range(100):
            order = S[i].argsort()[::-1]
            rank = int((order == i).nonzero()[0][0]) + 1
            top1 += rank == 1; top10 += rank <= 10
        print(f"ngram={ng} top1={top1}/100 top10={top10}/100", flush=True)


if __name__ == "__main__":
    main()
