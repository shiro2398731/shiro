"""CHID internal ranker on adapted encoder hidden states (not MLM scores)."""
from __future__ import annotations

import collections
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
sys.path.insert(0, str(ROOT))
from src.L5_cognition.language_modules import load as load_module  # noqa: E402
from tools.chid_mlm_rank_v2 import examples  # noqa: E402

CHID = ROOT / "data/eval/clue/chid"
NAME = "mmdjiji/bert-chinese-idioms"


def extract(exs, model, tok, defs, limit_pairs=None):
    rows, y = [], []
    for ctx, cands, gold in exs:
        for i, c in enumerate(cands):
            text = ctx.replace("[TARGET]", c) + " 释义：" + defs.get(c, "")
            b = tok(text, return_tensors="pt", truncation=True, max_length=256)
            with torch.no_grad():
                h = model(**b).last_hidden_state[0]
                v = h[0].detach().cpu().numpy()  # CLS pooled
            rows.append(v)
            y.append(1 if i == gold else 0)
    return np.asarray(rows, dtype=np.float32), np.asarray(y)


def main():
    torch.set_num_threads(4)
    mod = load_module("chid_idiom_v2")
    assert mod["ok"]
    base = AutoModel.from_pretrained(NAME, local_files_only=True)
    sd = torch.load(pathlib.Path(mod["path"]) / "model_fp16.pt", map_location="cpu")
    sd = {k.removeprefix("bert."): torch.nan_to_num(v.float(), nan=0.0, posinf=0.0, neginf=0.0)
          for k, v in sd.items() if k.startswith("bert.") and torch.is_tensor(v) and torch.is_floating_point(v)}
    missing, unexpected = base.load_state_dict(sd, strict=False)
    print("missing", len(missing), "unexpected", len(unexpected), flush=True)
    base.eval()
    tok = AutoTokenizer.from_pretrained(mod["path"], local_files_only=True)
    defs = json.load((CHID / "idiomDict.json").open(encoding="utf-8"))
    tr = examples("train", 300)
    te = examples("dev", 100)
    Xtr, ytr = extract(tr, base, tok, defs)
    Xte, _ = extract(te, base, tok, defs)
    for name, clf in (
        ("logreg", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced"))),
        ("mlp", make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(128,), max_iter=80, random_state=42)))):
        clf.fit(Xtr, ytr)
        ok = 0
        for j, (_, cands, gold) in enumerate(te):
            sc = clf.decision_function(Xte[j * 10:(j + 1) * 10]) if hasattr(clf, "decision_function") else clf.predict_proba(Xte[j * 10:(j + 1) * 10])[:, 1]
            ok += int(int(np.argmax(sc)) == gold)
        print(name, "frozen100", ok, "/100", flush=True)


if __name__ == "__main__":
    main()
