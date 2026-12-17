"""Train HER internal NLI classifier on 330M encoder hidden states.

Boundary: the external encoder is only a language input; no external NLI
classifier head is used for the final decision. The internal MLP is trained
on OCNLI train and dev101-1100 only; frozen100 is evaluated once at the end.
"""
from __future__ import annotations

import pathlib
import sys
import time

import numpy as np
import torch
from sklearn.neural_network import MLPClassifier
from transformers import AutoModel, AutoTokenizer

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.ocnli_train import TRAIN, DEV, LABEL2ID, load_jsonl  # noqa: E402

NAME = "IDEA-CCNL/Erlangshen-Roberta-330M-NLI"
TRAIN_LIMIT = 6000
FEAT = ROOT / "data/eval/encoder330_feats.npz"


def extract(rows, tok, model):
    out = []
    for start in range(0, len(rows), 64):
        chunk = rows[start:start + 64]
        b = tok([r["sentence1"] for r in chunk],
                [r["sentence2"] for r in chunk], padding=True,
                truncation=True, max_length=96, return_tensors="pt")
        with torch.no_grad():
            h = model(**b).last_hidden_state
            mask = b["attention_mask"].unsqueeze(-1).float()
            pooled = (h * mask).sum(1) / mask.sum(1).clamp(min=1)
        out.append(pooled.cpu().numpy())
        if start % 640 == 0:
            print(f"extract {start}/{len(rows)}", flush=True)
    return np.vstack(out)


def main():
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(NAME)
    model = AutoModel.from_pretrained(NAME).eval()
    train_rows = [r for r in load_jsonl(TRAIN, TRAIN_LIMIT)
                  if r.get("label") in LABEL2ID]
    dev_rows = load_jsonl(DEV, 1100)
    t0 = time.time()
    Xtr = extract(train_rows, tok, model)
    print(f"train features {Xtr.shape} in {time.time()-t0:.1f}s", flush=True)
    Xall = extract(dev_rows, tok, model)
    np.savez(FEAT, Xtr=Xtr, Xdev=Xall, ytr=np.asarray(
        [LABEL2ID[r["label"]] for r in train_rows]))
    clf = MLPClassifier(hidden_layer_sizes=(128,), max_iter=40,
                        random_state=42, verbose=False)
    clf.fit(Xtr, [LABEL2ID[r["label"]] for r in train_rows])
    for name, subset, X in (("dev101-1100", dev_rows[100:1100], Xall[100:1100]),
                            ("frozen100", dev_rows[:100], Xall[:100])):
        valid = [(i, r) for i, r in enumerate(subset)
                 if r.get("label") in LABEL2ID]
        pred = clf.predict(X[[i for i, _ in valid]])
        correct = sum(int(pred[j] == LABEL2ID[r["label"]])
                      for j, (_, r) in enumerate(valid))
        print(f"{name}: {correct}/{len(valid)} = {correct/len(valid):.1%}",
              flush=True)


if __name__ == "__main__":
    main()
