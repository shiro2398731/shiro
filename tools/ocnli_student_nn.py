"""Self-contained OCNLI neural student: char n-gram EmbeddingBag + MLP, no encoder."""
from __future__ import annotations

import json
import pathlib
import random
import sys

import numpy as np
import torch
import torch.nn as nn

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIM = 20000
EMB = 64
LABELS = {"entailment": 0, "neutral": 1, "contradiction": 2}


def load(path, limit=None):
    rows = []
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("label") in LABELS:
                rows.append((r["sentence1"], r["sentence2"], LABELS[r["label"]]))
                if limit and len(rows) >= limit:
                    break
    return rows


def ids(text):
    s = "".join(ch for ch in str(text) if ch.isalnum() or "\u4e00" <= ch <= "\u9fff")
    out = [hash(ch) % DIM for ch in s]
    out += [hash(s[i:i + 2]) % DIM for i in range(len(s) - 1)]
    return out or [0]


class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.emb = nn.EmbeddingBag(DIM, EMB, mode="mean")
        self.mlp = nn.Sequential(nn.Linear(EMB * 4, 256), nn.ReLU(),
                                 nn.Linear(256, 128), nn.ReLU(), nn.Linear(128, 3))

    def forward(self, ids1, off1, ids2, off2):
        e1 = self.emb(ids1, off1)
        e2 = self.emb(ids2, off2)
        return self.mlp(torch.cat([e1, e2, (e1 - e2).abs(), e1 * e2], dim=1))


def batch(rows, tok):
    a = [tok(r[0]) for r in rows]
    b = [tok(r[1]) for r in rows]
    def pack(xs):
        flat, off = [], []
        for x in xs:
            off.append(len(flat))
            flat.extend(x)
        return torch.tensor(flat, dtype=torch.long), torch.tensor(off, dtype=torch.long)
    i1, o1 = pack(a)
    i2, o2 = pack(b)
    return i1, o1, i2, o2, torch.tensor([r[2] for r in rows], dtype=torch.long)


def evaluate(model, rows, tok):
    model.eval()
    ok = 0
    with torch.no_grad():
        for start in range(0, len(rows), 256):
            chunk = rows[start:start + 256]
            i1, o1, i2, o2, y = batch(chunk, tok)
            ok += int((model(i1, o1, i2, o2).argmax(1) == y).sum())
    return ok, len(rows)


def main():
    torch.set_num_threads(4)
    torch.manual_seed(42); random.seed(42)
    tr = load(ROOT / "data/eval/ocnli_train.json")
    dev = load(ROOT / "data/eval/ocnli_dev.json", 1100)
    model = Net()
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    for ep in range(3):
        random.shuffle(tr)
        model.train()
        for start in range(0, len(tr), 128):
            chunk = tr[start:start + 128]
            i1, o1, i2, o2, y = batch(chunk, ids)
            opt.zero_grad()
            loss = nn.functional.cross_entropy(model(i1, o1, i2, o2), y)
            loss.backward()
            opt.step()
        a = evaluate(model, dev[100:1100], ids)
        b = evaluate(model, dev[:100], ids)
        print(f"epoch {ep+1}: dev={a[0]}/{a[1]} frozen={b[0]}/{b[1]}", flush=True)
    torch.save(model.state_dict(), ROOT / "data/eval/ocnli_student_embed.pt")


if __name__ == "__main__":
    main()
