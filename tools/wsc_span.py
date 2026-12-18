"""WSC with explicit span-question prompt + 330M hidden states, internal MLP."""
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

ROOT = pathlib.Path(__file__).resolve().parents[2]
ROOT = pathlib.Path(__file__).resolve().parents[2]
BASE = ROOT if (ROOT / "src").exists() else pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
WSC = BASE / "data/eval/clue/wsc"
NAME = "IDEA-CCNL/Erlangshen-Roberta-330M-NLI"


def load(name):
    return [json.loads(l) for l in (WSC / f"{name}.json").open(encoding="utf-8") if l.strip()]


def prompt(r):
    t = r["target"]
    return (f"句子：{r['text']}\n问题：句子中的“{t['span2_text']}”"
            f"是指“{t['span1_text']}”吗？")


def extract(rows, tok, model):
    out = []
    for start in range(0, len(rows), 32):
        chunk = rows[start:start + 32]
        b = tok([prompt(r) for r in chunk], padding=True,
                truncation=True, max_length=180, return_tensors="pt")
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
    train, dev = load("train"), load("dev")[:100]
    Xtr = extract(train, tok, model)
    Xdev = extract(dev, tok, model)
    ytr = np.asarray([1 if r["label"] == "true" else 0 for r in train])
    ydev = np.asarray([1 if r["label"] == "true" else 0 for r in dev])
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
