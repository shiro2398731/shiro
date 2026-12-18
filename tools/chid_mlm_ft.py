"""Adapt the idiom MLM encoder on CHID train via candidate listwise MLM loss (CPU, background)."""
from __future__ import annotations

import json
import pathlib
import re
import sys
import time

import torch
from torch.nn import functional as F
from transformers import AutoModelForMaskedLM, AutoTokenizer

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHID = ROOT / "data/eval/clue/chid"
NAME = "mmdjiji/bert-chinese-idioms"
PLACE = re.compile(r"#idiom\d+#")
N_TRAIN = 1500
OUT = ROOT / "data/eval/chid_mlm_ft"


def examples(split, limit):
    rows = [json.loads(l) for l in (CHID / f"{split}.json").open(encoding="utf-8") if l.strip()]
    ans = json.load((CHID / f"{split}_answer.json").open(encoding="utf-8"))
    out = []
    for r in rows:
        for content in r["content"]:
            for m in PLACE.finditer(content):
                key = m.group(0)
                if key not in ans:
                    continue
                ctx = content[max(0, m.start() - 100):m.end() + 100]
                out.append((ctx, r["candidates"], ans[key]))
                if len(out) >= limit:
                    return out
    return out


def scores_for(model, tok, text, cands, device):
    b = tok(text, return_tensors="pt", truncation=True, max_length=512, padding=False).to(device)
    out = model(**b).logits[0]
    ids = b["input_ids"][0].tolist()
    mpos = [i for i, x in enumerate(ids) if x == tok.mask_token_id][:4]
    sc = []
    for c in cands:
        cids = tok(c, add_special_tokens=False)["input_ids"][:len(mpos)]
        s = 0.0
        for k, tid in enumerate(cids):
            s += F.log_softmax(out[mpos[k]], dim=-1)[tid]
        sc.append(s)
    return torch.stack(sc)


def evaluate(model, tok, exs, device):
    model.eval()
    ok = 0
    with torch.no_grad():
        for ctx, cands, gold in exs:
            s = scores_for(model, tok, PLACE.sub("[MASK][MASK][MASK][MASK]", ctx), cands, device)
            ok += int(int(s.argmax()) == gold)
    return ok


def main():
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(NAME)
    model = AutoModelForMaskedLM.from_pretrained(NAME)
    tr = examples("train", N_TRAIN)
    dev = examples("dev", 100)
    opt = torch.optim.AdamW(model.parameters(), lr=2e-5)
    print("train", len(tr), "dev", len(dev), flush=True)
    print("base frozen100", evaluate(model, tok, dev, "cpu"), flush=True)
    for ep in range(2):
        model.train()
        t0 = time.time()
        total = 0.0
        for i, (ctx, cands, gold) in enumerate(tr):
            opt.zero_grad()
            s = scores_for(model, tok, PLACE.sub("[MASK][MASK][MASK][MASK]", ctx), cands, "cpu")
            loss = F.cross_entropy(s.unsqueeze(0), torch.tensor([gold]))
            loss.backward()
            opt.step()
            total += float(loss.detach())
            if i % 100 == 0:
                print(f"ep{ep} {i}/{len(tr)} loss={total/(i+1):.3f} "
                      f"time={time.time()-t0:.0f}s", flush=True)
        print(f"epoch {ep+1} done {time.time()-t0:.0f}s frozen100",
              evaluate(model, tok, dev, "cpu"), flush=True)
        OUT.mkdir(parents=True, exist_ok=True)
        torch.save({k: v.detach().cpu().half() for k, v in model.state_dict().items()}, OUT / 'model_fp16.pt')
        tok.save_pretrained(OUT)


if __name__ == "__main__":
    main()
