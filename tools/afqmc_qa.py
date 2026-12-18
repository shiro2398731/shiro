"""AFQMC with QA encoder hidden states + internal classifier (train only)."""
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
AFQMC = ROOT / "data/eval/clue/afqmc"
NAME = "uer/roberta-base-chinese-extractive-qa"


def read(name, limit):
    rows = []
    with (AFQMC / f"{name}.json").open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            if "label" in r:
                rows.append((r["sentence1"], r["sentence2"], int(r["label"])))
            if len(rows) >= limit:
                break
    return rows


def extract(rows, tok, model):
    out = []
    for start in range(0, len(rows), 32):
        chunk = rows[start:start + 32]
        b = tok([r[0] for r in chunk], [r[1] for r in chunk], padding=True,
                truncation=True, max_length=128, return_tensors="pt")
        with torch.no_grad():
            h = model(**b).last_hidden_state
            mask = b["attention_mask"].unsqueeze(-1).float()
            out.append(((h * mask).sum(1) / mask.sum(1).clamp(min=1)).cpu().numpy())
        if start % 160 == 0:
            print("extract", start, "/", len(rows), flush=True)
    return np.vstack(out)


def main():
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(NAME)
    model = AutoModel.from_pretrained(NAME).eval()
    tr = read("train", 1000)
    ev = read("dev", 100)
    Xtr = extract(tr, tok, model)
    Xev = extract(ev, tok, model)
    ytr = np.asarray([r[2] for r in tr])
    yev = np.asarray([r[2] for r in ev])
    np.savez(ROOT / "data/eval/afqmc_qa_feats.npz", Xtr=Xtr, Xev=Xev, ytr=ytr, yev=yev)
    for name, clf in (
            ("logreg", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))),
            ("mlp", make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(128,), max_iter=80, random_state=42)))):
        clf.fit(Xtr, ytr)
        p = clf.predict(Xev)
        print(name, f"train={(clf.predict(Xtr)==ytr).mean():.1%}",
              f"frozen dev100={(p==yev).sum()}/100={(p==yev).mean():.1%}", flush=True)


if __name__ == "__main__":
    main()
