"""WSC coreference: internal classifier on 330M encoder hidden states.
Train on WSC train only; dev first100 is frozen (evaluated after training).
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from transformers import AutoModel, AutoTokenizer

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
WSC = ROOT / "data/eval/clue/wsc"
NAME = "IDEA-CCNL/Erlangshen-Roberta-330M-NLI"
FEAT = ROOT / "data/eval/wsc330_feats.npz"


def load(name):
    return [json.loads(l) for l in (WSC / f"{name}.json").open(encoding="utf-8") if l.strip()]


def extract(rows, tok, model):
    out = []
    for start in range(0, len(rows), 32):
        chunk = rows[start:start + 32]
        b = tok([r["text"] for r in chunk], padding=True,
                truncation=True, max_length=128, return_tensors="pt")
        with torch.no_grad():
            h = model(**b).last_hidden_state
            mask = b["attention_mask"].unsqueeze(-1).float()
            pooled = (h * mask).sum(1) / mask.sum(1).clamp(min=1)
        out.append(pooled.cpu().numpy())
        if start % 160 == 0:
            print("extract", start, "/", len(rows), flush=True)
    return np.vstack(out)


def main():
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(NAME)
    model = AutoModel.from_pretrained(NAME).eval()
    train = load("train")
    dev = load("dev")[:100]
    t0 = time.time()
    Xtr = extract(train, tok, model)
    Xdev = extract(dev, tok, model)
    print("features", Xtr.shape, Xdev.shape, f"{time.time()-t0:.1f}s", flush=True)
    ytr = np.asarray([1 if r["label"] == "true" else 0 for r in train])
    ydev = np.asarray([1 if r["label"] == "true" else 0 for r in dev])
    np.savez(FEAT, Xtr=Xtr, Xdev=Xdev, ytr=ytr, ydev=ydev)
    for name, clf in (
            ("logreg", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))),
            ("mlp", make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(128,), max_iter=80, random_state=42)))):
        clf.fit(Xtr, ytr)
        p = clf.predict(Xdev)
        print(name, f"trainacc={(clf.predict(Xtr)==ytr).mean():.1%}",
              f"frozen dev100={(p==ydev).sum()}/{len(ydev)}={(p==ydev).mean():.1%}",
              flush=True)


if __name__ == "__main__":
    main()
