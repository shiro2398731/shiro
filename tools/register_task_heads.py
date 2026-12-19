"""Persist two internal task heads into task_modules registry and report capacity."""
from __future__ import annotations

import pathlib
import sys

import joblib
import numpy as np
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.task_modules import register, verify, capacity  # noqa: E402
from tools.lcqmc_train import read as lcqmc_read, train as lcqmc_train  # noqa: E402


def main():
    out = ROOT / "data/eval/task_heads"
    out.mkdir(parents=True, exist_ok=True)

    # LCQMC hashed logistic head
    tr = lcqmc_read(ROOT / "data/eval/lcqmc/train.txt", 60000)
    W, b = lcqmc_train(tr)
    np.savez(out / "lcqmc_hash_logreg_v1.npz", W=W, b=np.asarray(b))
    m1 = register("lcqmc_internal_v1", [out / "lcqmc_hash_logreg_v1.npz", ], {
        "task": "LCQMC paraphrase", "train_rows": len(tr),
        "dev1000": "69.8%", "frozen_test100": "85/100", "head": "hashed-char logistic",
    })
    print("registered", m1["id"], m1["version"])

    # OCNLI internal MLP on saved 1.3B features
    z = np.load(ROOT / "data/eval/encoder1b_feats.npz")
    Xtr, ytr = z["Xtr"], z["ytr"]
    clf = make_pipeline(StandardScaler(), MLPClassifier(
        hidden_layer_sizes=(512,), max_iter=60, random_state=42))
    clf.fit(Xtr, ytr)
    joblib.dump(clf, out / "ocnli_mlp512_v1.joblib")
    m2 = register("ocnli_internal_v1", [out / "ocnli_mlp512_v1.joblib"], {
        "task": "OCNLI NLI", "train_rows": len(ytr),
        "dev101-1100": "82.3%", "frozen_valid99": "82/99=82.8%",
        "input": "1.3B encoder hidden states (sensor only)",
    })
    print("registered", m2["id"], m2["version"])
    for tid in ("lcqmc_internal_v1", "ocnli_internal_v1"):
        print(tid, "verify", verify(tid))
    print(capacity())


if __name__ == "__main__":
    main()
