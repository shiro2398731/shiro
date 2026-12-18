"""CHID: internal ranker on 330M encoder states for context+idiom+definition."""
from __future__ import annotations

import json
import pathlib
import re
import sys

import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from transformers import AutoModel, AutoTokenizer

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.chid_eval import examples  # noqa: E402

CHID = ROOT / "data/eval/clue/chid"
NAME = "IDEA-CNL/placeholder"
NAME = "uer/roberta-base-chinese-extractive-qa"
TRAIN_BLANKS = 150


def load_examples(split, limit):
    rows = [json.loads(l) for l in (CHID / f"{split}.json").open(encoding="utf-8") if l.strip()]
    ans = json.load((CHID / f"{split}_answer.json").open(encoding="utf-8"))
    out = []
    for r in rows:
        for content in r["content"]:
            for m in re.finditer(r"#idiom\d+#", content):
                key = m.group(0)
                if key not in ans:
                    continue
                ctx = content[max(0, m.start() - 100):m.end() + 100]
                out.append((ctx, r["candidates"], ans[key]))
                if len(out) >= limit:
                    return out
    return out


def text(ctx, cand, d):
    return f"上下文：{ctx} 候选成语：{cand} 释义：{d.get(cand, '')}"


def extract(rows, cands, defs, tok, model):
    out = []
    for start in range(0, len(rows), 32):
        chunk = rows[start:start + 32]
        texts = [text(c, cand, defs) for c, cs, g, cand in chunk]
        b = tok(texts, padding=True, truncation=True, max_length=160, return_tensors="pt")
        with torch.no_grad():
            h = model(**b).last_hidden_state
            mask = b["attention_mask"].unsqueeze(-1).float()
            out.append(((h * mask).sum(1) / mask.sum(1).clamp(min=1)).cpu().numpy())
        if start % 160 == 0:
            print("extract", start, "/", len(rows), flush=True)
    return np.vstack(out)


def main():
    torch.set_num_threads(4)
    defs = json.load((CHID / "idiomDict.json").open(encoding="utf-8"))
    tok = AutoTokenizer.from_pretrained(NAME)
    model = AutoModel.from_pretrained(NAME).eval()
    train_ex = load_examples("train", TRAIN_BLANKS)
    frozen_ex = load_examples("dev", 100)
    train_rows, train_y = [], []
    for ctx, cands, gold in train_ex:
        for i, c in enumerate(cands):
            train_rows.append((ctx, cands, gold, c))
            train_y.append(1 if i == gold else 0)
    test_rows, test_y = [], []
    for ctx, cands, gold in frozen_ex:
        for i, c in enumerate(cands):
            test_rows.append((ctx, cands, gold, c))
            test_y.append(1 if i == gold else 0)
    print("pairs", len(train_rows), len(test_rows), flush=True)
    Xtr = extract(train_rows, None, defs, tok, model)
    Xte = extract(test_rows, None, defs, tok, model)
    ytr = np.asarray(train_y)
    for name, clf in (
            ("logreg", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced"))),
            ("mlp", make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(128,), max_iter=80, random_state=42)))):
        clf.fit(Xtr, ytr)
        pred = clf.predict(Xte)
        ok = 0
        for j, (ctx, cands, gold) in enumerate(frozen_ex):
            scores = clf.decision_function(Xte[j * 10:(j + 1) * 10]) if hasattr(clf, "decision_function") else clf.predict_proba(Xte[j * 10:(j + 1) * 10])[:, 1]
            ok += int(int(np.argmax(scores)) == gold)
        print(name, f"trainacc={(clf.predict(Xtr)==ytr).mean():.1%}",
              f"frozen100={ok}/100={ok/100:.1%}", flush=True)


if __name__ == "__main__":
    main()

