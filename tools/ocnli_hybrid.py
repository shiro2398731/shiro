"""Hybrid NLI: frozen encoder probabilities + non-LLM symbolic meta features.

Meta classifier is trained on dev101-1100 only; frozen dev100 is untouched.
Run with global Python (torch/transformers).
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.ocnli_train import DEV, LABEL2ID, LABELS, load_jsonl, grams, norm, NEG  # noqa: E402

NAMES = ["IDEA-CCNL/Erlangshen-Roberta-110M-NLI",
         "IDEA-CCNL/Erlangshen-Roberta-330M-NLI"]
PROBS = ROOT / "data/eval/ocnli_enc_probs.npz"


def encode(rows):
    if PROBS.exists():
        z = np.load(PROBS, allow_pickle=True)
        if len(z["probs"]) == len(rows):
            return z["probs"]
    pairs = [(AutoTokenizer.from_pretrained(n),
              AutoModelForSequenceClassification.from_pretrained(n).eval())
             for n in NAMES]
    out = []
    for start in range(0, len(rows), 32):
        chunk = rows[start:start + 32]
        probs = None
        idmap = None
        for tok, model in pairs:
            b = tok([r["sentence1"] for r in chunk],
                    [r["sentence2"] for r in chunk], padding=True,
                    truncation=True, max_length=128, return_tensors="pt")
            with torch.no_grad():
                p = torch.softmax(model(**b).logits, dim=1)
            if probs is None:
                probs = p
                idmap = model.config.id2label
            else:
                mapped = torch.zeros_like(p)
                for src, dst in model.config.id2label.items():
                    for ref, name in idmap.items():
                        if name.lower() == dst.lower():
                            mapped[:, int(ref)] = p[:, int(src)]
                probs = probs + mapped
        probs = (probs / 2).numpy()
        out.extend(probs.tolist())
    out = np.asarray(out, dtype=np.float32)
    np.savez(PROBS, probs=out)
    return out


def meta_features(row):
    s1, s2 = row["sentence1"], row["sentence2"]
    g1, g2 = grams(s1), grams(s2)
    n1, n2 = norm(s1), norm(s2)
    u1, u2 = set(n1), set(n2)
    neg1 = float(bool(set(n1) & NEG))
    neg2 = float(bool(set(n2) & NEG))
    num1 = set(ch for ch in n1 if ch.isdigit())
    num2 = set(ch for ch in n2 if ch.isdigit())
    overlap = len(g1 & g2) / max(1, len(g2))
    uoverlap = len(u1 & u2) / max(1, len(u2))
    return [
        overlap, uoverlap, len(n2) / max(1, len(n1)),
        float(len(n1) == 0 or len(n2) == 0), neg1, neg2,
        float(neg1 != neg2), float(num1 == num2),
        float(len(num1) > 0 and len(num2) > 0 and num1 != num2),
    ]


def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def train_meta(X, y, epochs=400, lr=0.2):
    D = X.shape[1]
    W = np.zeros((D, 3), dtype=np.float64)
    b = np.zeros(3, dtype=np.float64)
    for _ in range(epochs):
        p = softmax(X @ W + b)
        p[np.arange(len(y)), y] -= 1.0
        W -= lr * (X.T @ p) / len(y) + 1e-4 * W
        b -= lr * p.mean(axis=0)
    return W, b


def main():
    rows = load_jsonl(DEV, 1100)
    probs = encode(rows)
    X = np.asarray([meta_features(r) for r in rows], dtype=np.float64)
    X = np.hstack([np.log(probs + 1e-6), X])
    train_idx = [i for i in range(100, 1100) if rows[i].get("label") in LABEL2ID]
    Xtr = X[train_idx]
    ytr = np.asarray([LABEL2ID[rows[i]["label"]] for i in train_idx])
    W, b = train_meta(Xtr, ytr)
    for name, idx in (("dev101-1100", train_idx),
                      ("frozen100", [i for i in range(100)
                                     if rows[i].get("label") in LABEL2ID])):
        pred = np.argmax(X[idx] @ W + b, axis=1)
        correct = int((pred == ytr).sum()) if name == "dev101-1100" else int(
            sum(pred[j] == LABEL2ID[rows[i]["label"]]
                for j, i in enumerate(idx)))
        print(f"{name}: {correct}/{len(idx)} = {correct/len(idx):.1%}")
    # language-only baselines for attribution
    for name, idx in (("dev101-1100", train_idx),
                      ("frozen100", [i for i in range(100)
                                     if rows[i].get("label") in LABEL2ID])):
        pred = probs[idx].argmax(axis=1)
        y = np.asarray([LABEL2ID[rows[i]["label"]] for i in idx])
        print(f"language-only {name}: {int((pred == y).sum())}/{len(idx)}")


if __name__ == "__main__":
    main()
