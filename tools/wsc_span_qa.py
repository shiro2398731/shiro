"""WSC: span-position hidden states from a 330M encoder + internal MLP."""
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

BASE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
WSC = BASE / "data/eval/clue/wsc"
NAME = "uer/roberta-base-chinese-extractive-qa"


def load(name):
    return [json.loads(l) for l in (WSC / f"{name}.json").open(encoding="utf-8") if l.strip()]


def extract(rows, tok, model):
    out = []
    fast = tok.is_fast
    if not fast:
        print("WARN tokenizer not fast: spans unavailable", flush=True)
    for start in range(0, len(rows), 16):
        chunk = rows[start:start + 16]
        enc = tok([r["text"] for r in chunk], padding=True,
                  truncation=True, max_length=180, return_tensors="pt",
                  return_offsets_mapping=fast)
        offs = enc.pop("offset_mapping") if fast else None
        with torch.no_grad():
            h = model(**enc).last_hidden_state
        for j, r in enumerate(chunk):
            t = r["target"]
            s1, e1 = t["span1_index"], t["span1_index"] + len(t["span1_text"])
            s2, e2 = t["span2_index"], t["span2_index"] + len(t["span2_text"])
            def pool(s, e):
                if fast:
                    idx = [k for k, (a, b) in enumerate(offs[j].tolist())
                           if b > s and a < e]
                    if not idx:
                        idx = [0]
                    return h[j, idx].mean(0).numpy()
                return h[j, 0].numpy()
            h1, h2 = pool(s1, e1), pool(s2, e2)
            out.append(np.concatenate([h1, h2, h1 - h2, h2 - h1]))
        print("extract", start, "/", len(rows), flush=True)
    return np.vstack(out)


def main():
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(NAME)
    model = AutoModel.from_pretrained(NAME).eval()
    train, dev = load("train"), load("dev")[:100]
    Xtr = extract(train, tok, model)
    Xdev = extract(dev, tok, model)
    ytr = np.asarray([1 if r["label"] == "true" else 0 for r in train])
    ydev = np.asarray([1 if r["label"] == "true" else 0 for r in dev])
    np.savez(BASE / "data/eval/wsc_span_feats.npz", Xtr=Xtr, Xdev=Xdev, ytr=ytr, ydev=ydev)
    for name, clf in (
            ("logreg", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))),
            ("mlp128", make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(128,), max_iter=80, random_state=42))),
            ("mlp256", make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(256,), max_iter=80, random_state=42)))):
        clf.fit(Xtr, ytr)
        p = clf.predict(Xdev)
        print(name, f"trainacc={(clf.predict(Xtr)==ytr).mean():.1%}",
              f"frozen dev100={(p==ydev).sum()}/{len(ydev)}={(p==ydev).mean():.1%}", flush=True)


if __name__ == "__main__":
    main()

