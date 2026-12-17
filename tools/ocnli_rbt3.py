"""Fine-tune small pretrained Chinese RoBERTa encoder (hfl/rbt3) on OCNLI.

Run with the global Python that has torch/transformers. This is an encoder-only
language layer model, not a generative LLM. Frozen dev100 is evaluated after
training only.
"""
from __future__ import annotations

import os
import pathlib
import sys
import time

import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.ocnli_train import (  # noqa: E402
    TRAIN, DEV, LABEL2ID, load_jsonl,
)

MODEL_DIR = ROOT / "data/eval/rbt3_nli"
MODEL_NAME = os.environ.get("NLI_MODEL", "hfl/rbt3")
TRAIN_LIMIT = int(os.environ.get("NLI_TRAIN_LIMIT", "12000"))
EPOCHS = int(os.environ.get("NLI_EPOCHS", "2"))


class DS(Dataset):
    def __init__(self, rows, tok):
        self.rows = rows
        self.tok = tok

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        r = self.rows[i]
        x = self.tok(r["sentence1"], r["sentence2"], truncation=True,
                     max_length=64, return_tensors=None)
        return {k: torch.tensor(v) for k, v in x.items()}, LABEL2ID[r["label"]]


def collate(tok):
    def fn(batch):
        xs, ys = zip(*batch)
        out = tok.pad(list(xs), padding=True, return_tensors="pt")
        return out, torch.tensor(ys)
    return fn


def main():
    torch.set_num_threads(4)
    train_rows = [r for r in load_jsonl(TRAIN, TRAIN_LIMIT)
                  if r.get("label") in LABEL2ID]
    print(f"model={MODEL_NAME} train={len(train_rows)} epochs={EPOCHS}",
          flush=True)
    tok = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_NAME, num_labels=3)
    ds = DS(train_rows, tok)
    dl = DataLoader(ds, batch_size=32, shuffle=True, collate_fn=collate(tok))
    opt = torch.optim.AdamW(model.parameters(), lr=3e-5)
    model.train()
    for ep in range(EPOCHS):
        t0 = time.time()
        for step, (batch, y) in enumerate(dl):
            opt.zero_grad()
            out = model(**batch, labels=y)
            out.loss.backward()
            opt.step()
            if step % 50 == 0:
                print(f"ep{ep} step{step}/{len(dl)} loss={out.loss.item():.3f}",
                      flush=True)
        print(f"epoch {ep+1} done in {time.time()-t0:.1f}s", flush=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(MODEL_DIR)
    tok.save_pretrained(MODEL_DIR)
    model.eval()
    for name, subset in (("dev101-1100", load_jsonl(DEV, 1100)[100:1100]),
                         ("frozen100", load_jsonl(DEV, 100))):
        valid = [r for r in subset if r.get("label") in LABEL2ID]
        ds = DS(valid, tok)
        dl = DataLoader(ds, batch_size=32, shuffle=False,
                        collate_fn=collate(tok))
        correct = 0
        with torch.no_grad():
            for batch, y in dl:
                pred = model(**batch).logits.argmax(dim=1)
                correct += int((pred == y).sum().item())
        print(f"{name}: {correct}/{len(valid)} = {correct/len(valid):.1%}",
              flush=True)


if __name__ == "__main__":
    main()
