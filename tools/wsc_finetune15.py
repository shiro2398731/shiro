"""Fine-tune a Chinese encoder on WSC train only; frozen dev100 audit."""
from __future__ import annotations

import json
import pathlib
import sys

import torch
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
WSC = ROOT / "data/eval/clue/wsc"
NAME = "uer/roberta-base-chinese-extractive-qa"


def load(name):
    return [json.loads(l) for l in (WSC / f"{name}.json").open(encoding="utf-8") if l.strip()]


def prompt(r):
    t = r["target"]
    return (f"句子：{r['text']} 问题：句子中的“{t['span2_text']}”是指“{t['span1_text']}”吗？")


class DS(Dataset):
    def __init__(self, rows, tok):
        self.rows, self.tok = rows, tok

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        r = self.rows[i]
        x = self.tok(prompt(r), truncation=True, max_length=180)
        y = 1 if r["label"] == "true" else 0
        return {k: torch.tensor(v) for k, v in x.items()}, y


def collate(tok):
    def fn(batch):
        xs, ys = zip(*batch)
        out = tok.pad(list(xs), padding=True, return_tensors="pt")
        return out, torch.tensor(ys)
    return fn


def main():
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(NAME)
    train, dev = load("train"), load("dev")[:100]
    model = AutoModelForSequenceClassification.from_pretrained(NAME, num_labels=2)
    tr = DataLoader(DS(train, tok), batch_size=16, shuffle=True, collate_fn=collate(tok))
    ev = DataLoader(DS(dev, tok), batch_size=16, collate_fn=collate(tok))
    opt = torch.optim.AdamW(model.parameters(), lr=2e-5)
    for ep in range(15):
        model.train()
        for x, y in tr:
            opt.zero_grad()
            out = model(**x, labels=torch.tensor(y))
            out.loss.backward()
            opt.step()
        model.eval()
        correct = 0
        with torch.no_grad():
            for x, y in ev:
                p = model(**x).logits.argmax(1)
                correct += int((p == torch.tensor(y)).sum())
        print(f"epoch {ep+1}: frozen dev100 {correct}/100 = {correct/100:.1%}", flush=True)


if __name__ == "__main__":
    main()

