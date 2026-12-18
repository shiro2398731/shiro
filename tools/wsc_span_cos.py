"""WSC task-adapted encoder: span-vector cosine (repo architecture)."""
from __future__ import annotations

import json
import pathlib
import sys

import torch
from torch import nn
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModel, AutoTokenizer

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
WSC = ROOT / "data/eval/clue/wsc"
NAME = "uer/roberta-base-chinese-extractive-qa"


def load(name):
    return [json.loads(l) for l in (WSC / f"{name}.json").open(encoding="utf-8") if l.strip()]


class DS(Dataset):
    def __init__(self, rows, tok):
        self.rows, self.tok = rows, tok

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        r = self.rows[i]
        t = r["target"]
        enc = self.tok(r["text"], truncation=True, max_length=180,
                       return_offsets_mapping=True)
        ids = enc["input_ids"]
        offs = enc["offset_mapping"]
        def span(s, e):
            idx = [k for k, (a, b) in enumerate(offs) if b > s and a < e]
            return idx[0] if idx else 0, idx[-1] if idx else 0
        s1b, s1e = span(t["span1_index"], t["span1_index"] + len(t["span1_text"]))
        s2b, s2e = span(t["span2_index"], t["span2_index"] + len(t["span2_text"]))
        return ({"input_ids": torch.tensor(ids), "attention_mask": torch.ones(len(ids), dtype=torch.long)},
                torch.tensor([s1b, s1e, s2b, s2e]), torch.tensor(1 if r["label"] == "true" else 0))


def collate(tok):
    def fn(batch):
        xs, sp, y = zip(*batch)
        out = tok.pad([{"input_ids": x["input_ids"]} for x in xs], return_tensors="pt")
        return out, torch.stack(sp), torch.stack(y)
    return fn


def cos_score(model, x, sp):
    h = model(**x).last_hidden_state
    v1 = (h[torch.arange(h.size(0)), sp[:, 0]] + h[torch.arange(h.size(0)), sp[:, 1]]) / 2
    v2 = (h[torch.arange(h.size(0)), sp[:, 2]] + h[torch.arange(h.size(0)), sp[:, 3]]) / 2
    return torch.nn.functional.cosine_similarity(v1, v2, dim=1)


def main():
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(NAME)
    train, dev = load("train"), load("dev")[:100]
    model = AutoModel.from_pretrained(NAME)
    tr = DataLoader(DS(train, tok), batch_size=16, shuffle=True, collate_fn=collate(tok))
    ev = DataLoader(DS(dev, tok), batch_size=16, collate_fn=collate(tok))
    opt = torch.optim.AdamW(model.parameters(), lr=2e-5)
    loss_fn = nn.BCEWithLogitsLoss()
    for ep in range(15):
        model.train()
        tot = 0.0
        for x, sp, y in tr:
            opt.zero_grad()
            z = cos_score(model, x, sp)
            loss = loss_fn(z, y.float())
            loss.backward()
            opt.step()
            tot += float(loss) * len(y)
        model.eval()
        ok = 0
        with torch.no_grad():
            for x, sp, y in ev:
                p = (cos_score(model, x, sp) > 0).long()
                ok += int((p == y).sum())
        print(f"epoch {ep+1}: loss={tot/len(train):.3f} frozen dev100 {ok}/100 = {ok}%", flush=True)


if __name__ == "__main__":
    main()
