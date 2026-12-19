"""Distill encoder-feature teacher into a self-contained raw-text neural OCNLI student."""
from __future__ import annotations

import pathlib
import random
import sys

import numpy as np
import torch
import torch.nn as nn
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.ocnli_student_nn import Net, batch, evaluate, load  # noqa: E402
from tools.ocnli_student_nn import ids  # noqa: E402

LABELS = {"entailment": 0, "neutral": 1, "contradiction": 2}


def main():
    torch.set_num_threads(4)
    random.seed(42); torch.manual_seed(42)
    z = np.load(ROOT / "data/eval/encoder330_feats.npz")
    Xtr, ytr = z["Xtr"], z["ytr"]
    teacher = make_pipeline(StandardScaler(), MLPClassifier(
        hidden_layer_sizes=(128,), max_iter=60, random_state=42))
    teacher.fit(Xtr, ytr)
    soft = teacher.predict_proba(Xtr).astype(np.float32)
    rows = load(ROOT / "data/eval/ocnli_train.json", 6000)
    assert len(rows) == len(soft), (len(rows), len(soft))
    dev = load(ROOT / "data/eval/ocnli_dev.json", 1100)
    student = Net()
    opt = torch.optim.Adam(student.parameters(), lr=1e-3)
    for ep in range(3):
        random.shuffle(rows)
        student.train()
        for start in range(0, len(rows), 128):
            chunk = rows[start:start + 128]
            i1, o1, i2, o2, y = batch(chunk, ids)
            opt.zero_grad()
            logits = student(i1, o1, i2, o2)
            hard = nn.functional.cross_entropy(logits, y)
            soft_l = nn.functional.kl_div(
                nn.functional.log_softmax(logits, dim=1),
                torch.tensor(soft[start:start + 128]), reduction="batchmean")
            loss = hard + 0.7 * soft_l
            loss.backward(); opt.step()
        a = evaluate(student, dev[100:1100], ids)
        b = evaluate(student, dev[:100], ids)
        print(f"epoch {ep+1}: dev={a[0]}/{a[1]} frozen={b[0]}/{b[1]}", flush=True)


if __name__ == "__main__":
    main()
