"""OCNLI MLP with local TF-IDF+SVD sentence embeddings (no pretrained LM)."""
from __future__ import annotations

import pathlib
import sys

import numpy as np
from scipy.sparse import csr_matrix, hstack
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import normalize

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.ocnli_train import (  # noqa: E402
    TRAIN, DEV, LABEL2ID, DIM, load_jsonl, features, norm, grams, NEG,
)


def dense_features(rows, vec):
    out = []
    for row in rows:
        s1, s2 = row["sentence1"], row["sentence2"]
        g1, g2 = grams(s1), grams(s2)
        overlap = len(g1 & g2) / max(1, len(g2))
        n1, n2 = norm(s1), norm(s2)
        neg1 = bool(set(n1) & NEG)
        neg2 = bool(set(n2) & NEG)
        v1, v2 = vec(s1), vec(s2)
        cos = float(np.dot(v1, v2) / max(1e-9, np.linalg.norm(v1) * np.linalg.norm(v2)))
        out.append([overlap, cos, len(n2) / max(1, len(n1)),
                    float(neg1), float(neg2), float(neg1 != neg2),
                    float(set(ch for ch in n1 if ch.isdigit()) == set(ch for ch in n2 if ch.isdigit()))])
    return np.asarray(out, dtype=np.float32)


def sparse_matrix(rows):
    indptr = [0]
    indices = []
    for row in rows:
        ids = features(row["sentence1"], row["sentence2"])
        indices.extend(ids)
        indptr.append(len(indices))
    return csr_matrix((np.ones(len(indices), dtype=np.float32),
                       np.asarray(indices), np.asarray(indptr)),
                      shape=(len(rows), DIM))


def main():
    rows = load_jsonl(TRAIN)
    rows = [r for r in rows if r.get("label") in LABEL2ID]
    corpus = [r["sentence1"] for r in rows] + [r["sentence2"] for r in rows]
    tfidf = TfidfVectorizer(analyzer="char", ngram_range=(2, 3),
                            min_df=3, max_features=12000)
    Xt = tfidf.fit_transform(corpus)
    svd = TruncatedSVD(n_components=64, random_state=42)
    S = normalize(svd.fit_transform(Xt))
    n = len(rows)

    def vec(s):
        return svd.transform(tfidf.transform([s]))[0]

    Xbase = sparse_matrix(rows)
    Xd = dense_features(rows, vec)
    X = hstack([Xbase, csr_matrix(Xd)]).tocsr()
    y = np.asarray([LABEL2ID[r["label"]] for r in rows])
    print("train", X.shape, flush=True)
    clf = MLPClassifier(hidden_layer_sizes=(128,), activation="relu",
                        solver="adam", batch_size=256, max_iter=6,
                        learning_rate_init=0.001, random_state=42, verbose=True)
    clf.fit(X, y)
    for name, subset in (("dev101-1100", load_jsonl(DEV, 1100)[100:1100]),
                         ("frozen100", load_jsonl(DEV, 100))):
        valid = [(i, r) for i, r in enumerate(subset)
                 if r.get("label") in LABEL2ID]
        Xs = hstack([sparse_matrix([r for _, r in valid]),
                     csr_matrix(dense_features([r for _, r in valid], vec))]).tocsr()
        pred = clf.predict(Xs)
        correct = sum(int(pred[j] == LABEL2ID[r["label"]])
                      for j, (_, r) in enumerate(valid))
        print(f"{name}: {correct}/{len(valid)} = {correct/len(valid):.1%}",
              flush=True)


if __name__ == "__main__":
    main()
