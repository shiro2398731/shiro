"""Diagnostic idiom->definition retrieval with QA encoder hidden states (not self-contained)."""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer

ROOT = pathlib.Path(__file__).resolve().parent.parent
DICT = ROOT / "data/eval/clue/chid/idiomDict.json"
NAME = "uer/roberta-base-chinese-extractive-qa"


def encode(texts, tok, model, bs=32):
    out = []
    for start in range(0, len(texts), bs):
        b = tok(texts[start:start + bs], padding=True, truncation=True,
                max_length=128, return_tensors="pt")
        with torch.no_grad():
            h = model(**b).last_hidden_state
            mask = b["attention_mask"].unsqueeze(-1).float()
            v = ((h * mask).sum(1) / mask.sum(1).clamp(min=1)).cpu().numpy()
            v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-9
            out.append(v)
        print("extract", start, "/", len(texts), flush=True)
    return np.vstack(out)


def main():
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(NAME)
    model = AutoModel.from_pretrained(NAME).eval()
    items = list(json.load(DICT.open(encoding="utf-8")).items())
    defs = [str(d) for _, d in items]
    E = encode(defs, tok, model)
    Q = encode([w for w, _ in items[:100]], tok, model)
    scores = Q @ E.T
    top1 = top10 = 0
    for i in range(100):
        order = np.argsort(-scores[i])
        rank = int(np.where(order == i)[0][0]) + 1
        top1 += rank == 1; top10 += rank <= 10
    print(f"idiom encoder retrieval frozen100: top1={top1}/100 top10={top10}/100 (encoder-dependent)")


if __name__ == "__main__":
    main()
