"""TNEWS/IFLYTEK internal classifiers on QA encoder hidden states (input only)."""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from transformers import AutoModel, AutoTokenizer

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = ROOT / "data/eval/clue"
NAME = "uer/roberta-base-chinese-extractive-qa"


def read(name, split, limit):
    rows = []
    with (BASE / name / f"{split}.json").open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            rows.append((r["sentence"], str(r["label"])))
            if len(rows) >= limit:
                break
    return rows


def extract(rows, tok, model):
    out = []
    for start in range(0, len(rows), 32):
        chunk = rows[start:start + 32]
        b = tok([r[0] for r in chunk], padding=True, truncation=True,
                max_length=128, return_tensors="pt")
        with torch.no_grad():
            h = model(**b).last_hidden_state
            mask = b["attention_mask"].unsqueeze(-1).float()
            out.append(((h * mask).sum(1) / mask.sum(1).clamp(min=1)).cpu().numpy())
        print("extract", start, "/", len(rows), flush=True)
    return np.vstack(out)


def main():
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(NAME)
    model = AutoModel.from_pretrained(NAME).eval()
    for name in ("tnews", "iflytek"):
        tr = read(name, "train", 3000)
        ev = read(name, "dev", 100)
        Xtr = extract(tr, tok, model)
        Xev = extract(ev, tok, model)
        ytr = np.asarray([r[1] for r in tr])
        yev = np.asarray([r[1] for r in ev])
        for model_name, clf in (
            ("logreg", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))),
            ("mlp", make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(128,), max_iter=80, random_state=42)))):
            clf.fit(Xtr, ytr)
            p = clf.predict(Xev)
            print(name, model_name, "frozen100", int((p == yev).sum()), "/100", flush=True)


if __name__ == "__main__":
    main()
