"""Non-LLM OCNLI MLP on hashed pair features (from scratch, no pretrained LM)."""
from __future__ import annotations

import pathlib
import sys

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.neural_network import MLPClassifier

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.ocnli_train import (  # noqa: E402
    DIM, LABEL2ID, LABELS, load_jsonl, TRAIN, DEV, features,
)


def matrix(rows):
    indptr = [0]
    indices = []
    for row in rows:
        ids = features(row["sentence1"], row["sentence2"])
        indices.extend(ids)
        indptr.append(len(indices))
    data = np.ones(len(indices), dtype=np.float32)
    return csr_matrix((data, np.asarray(indices), np.asarray(indptr)),
                shape=(len(rows), DIM))


def main():
    rows = load_jsonl(TRAIN)
    rows = [r for r in rows if r.get("label") in LABEL2ID]
    X = matrix(rows)
    y = np.asarray([LABEL2ID[r["label"]] for r in rows])
    print(f"train matrix {X.shape} nnz={X.nnz}", flush=True)
    clf = MLPClassifier(hidden_layer_sizes=(128,), activation="relu",
                        solver="adam", batch_size=256, max_iter=6,
                        learning_rate_init=0.001, random_state=42,
                        verbose=True)
    clf.fit(X, y)
    for name, subset in (("dev101-1100", load_jsonl(DEV, 1100)[100:1100]),
                         ("frozen100", load_jsonl(DEV, 100))):
        Xs = matrix(subset)
        valid = [(i, r) for i, r in enumerate(subset)
                 if r.get("label") in LABEL2ID]
        pred = clf.predict(Xs[[i for i, _ in valid]])
        correct = sum(int(pred[j] == LABEL2ID[r["label"]])
                      for j, (_, r) in enumerate(valid))
        print(f"{name}: {correct}/{len(valid)} = {correct/len(valid):.1%}",
              flush=True)


if __name__ == "__main__":
    main()
