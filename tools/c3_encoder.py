"""C3 multiple-choice internal ranker on QA encoder hidden states."""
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
C3 = ROOT / "data/eval/clue/c3"
NAME = "uer/roberta-base-chinese-extractive-qa"


def load(split, limit):
    data = json.load((C3 / f"{split}.json").open(encoding="utf-8"))
    out = []
    for item in data:
        dialog, qas, qid = item[0], item[1], item[2]
        context = "\n".join(dialog) if isinstance(dialog, list) else str(dialog)
        for q in qas:
            out.append((context, q["question"], q["choice"], q["answer"]))
            if len(out) >= limit:
                return out
    return out


def extract(qs, tok, model):
    rows, y = [], []
    for qi, (ctx, q, choices, ans) in enumerate(qs):
        for ci, c in enumerate(choices):
            text = f"{ctx}\n问题：{q}\n选项：{c}"
            b = tok(text, return_tensors="pt", padding=True, truncation=True, max_length=256)
            with torch.no_grad():
                h = model(**b).last_hidden_state
                mask = b["attention_mask"].unsqueeze(-1).float()
                v = ((h * mask).sum(1) / mask.sum(1).clamp(min=1)).cpu().numpy()[0]
            rows.append(v)
            y.append(1 if c == ans else 0)
        if qi % 50 == 0:
            print("extract", qi, "/", len(qs), flush=True)
    return np.asarray(rows, dtype=np.float32), np.asarray(y)


def main():
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(NAME)
    model = AutoModel.from_pretrained(NAME).eval()
    tr = load("d-train", 300)
    te = load("d-dev", 100)
    Xtr, ytr = extract(tr, tok, model)
    Xte, _ = extract(te, tok, model)
    for name, clf in (
        ("logreg", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced"))),
        ("mlp", make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(128,), max_iter=80, random_state=42)))):
        clf.fit(Xtr, ytr)
        ok = 0
        offset = 0
        for j, (_, _, choices, ans) in enumerate(te):
            n = len(choices)
            Xi = Xte[offset:offset + n]
            offset += n
            sc = clf.decision_function(Xi) if hasattr(clf, "decision_function") else clf.predict_proba(Xi)[:, 1]
            ok += int(choices[int(np.argmax(sc))] == ans)
        print(name, "C3 frozen100", ok, "/100", flush=True)


if __name__ == "__main__":
    main()
