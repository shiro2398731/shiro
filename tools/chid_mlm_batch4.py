"""Batched CHID idiom MLM adaptation (CPU, long background)."""
from __future__ import annotations

import json
import pathlib
import re
import sys
import time

import torch
import torch.nn.functional as F
from transformers import AutoModelForMaskedLM, AutoTokenizer

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHID = ROOT / "data/eval/clue/chid"
NAME = "mmdjiji/bert-chinese-idioms"
BASE = ROOT / "data/eval/chid_mlm_ft4/model_fp16.pt"
OUT = ROOT / "data/eval/chid_mlm_ft5"
PLACE = re.compile(r"#idiom\d+#")
N_TRAIN = 6000


def load_ex(split, limit):
    rows = [json.loads(l) for l in (CHID / f"{split}.json").open(encoding="utf-8") if l.strip()]
    ans = json.load((CHID / f"{split}_answer.json").open(encoding="utf-8"))
    out = []
    for r in rows:
        for content in r["content"]:
            for m in PLACE.finditer(content):
                key = m.group(0)
                if key not in ans:
                    continue
                raw = content[max(0, m.start() - 100):m.end() + 100]
                before = len(raw[:m.start() - max(0, m.start() - 100)])
                ctx = raw[:before] + "[TARGET]" + raw[before + len(key):]
                ctx = PLACE.sub("□", ctx)
                out.append((ctx, r["candidates"], ans[key]))
                if len(out) >= limit:
                    return out
    return out


def eval_frozen(model, tok, ex):
    model.eval()
    ok = 0
    with torch.no_grad():
        for ctx, cands, gold in ex:
            text = ctx.replace("[TARGET]", "[MASK][MASK][MASK][MASK]")
            b = tok(text, return_tensors="pt", truncation=True, max_length=256)
            logits = model(**b).logits[0]
            mpos = [i for i, x in enumerate(b["input_ids"][0].tolist()) if x == tok.mask_token_id][:4]
            sc = []
            for c in cands:
                cids = tok(c, add_special_tokens=False)["input_ids"][:len(mpos)]
                sc.append(sum(float(F.log_softmax(logits[mpos[k]], -1)[tid]) for k, tid in enumerate(cids)))
            ok += int(max(range(len(sc)), key=lambda i: sc[i]) == gold)
    return ok


def main():
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(NAME, local_files_only=True)
    model = AutoModelForMaskedLM.from_pretrained(NAME, local_files_only=True)
    sd = torch.load(BASE, map_location="cpu")
    sd = {k: (torch.nan_to_num(v.float(), nan=0.0, posinf=0.0, neginf=0.0)
              if torch.is_tensor(v) and torch.is_floating_point(v) else v)
          for k, v in sd.items()}
    model.load_state_dict(sd, strict=False)
    model.float()
    tr = load_ex("train", N_TRAIN)
    dev = load_ex("dev", 100)
    print("train", len(tr), "base frozen100", eval_frozen(model, tok, dev), flush=True)
    # pre-tokenize candidates: [n,10,4]
    cand_ids = []
    for _, cands, _ in tr:
        row = []
        for c in cands:
            ids = tok(c, add_special_tokens=False)["input_ids"][:4]
            ids += [0] * (4 - len(ids))
            row.append(ids)
        cand_ids.append(row)
    opt = torch.optim.AdamW(model.parameters(), lr=3e-6)
    for ep in range(1):
        model.train()
        t0 = time.time()
        for start in range(0, len(tr), 32):
            chunk = tr[start:start + 32]
            texts = [c[0].replace("[TARGET]", "[MASK][MASK][MASK][MASK]") for c in chunk]
            b = tok(texts, padding=True, truncation=True, max_length=256, return_tensors="pt")
            out = model(**b).logits
            losses = []
            for j, (ctx, cands, gold) in enumerate(chunk):
                ids = b["input_ids"][j].tolist()
                mpos = [i for i, x in enumerate(ids) if x == tok.mask_token_id][:4]
                if len(mpos) < 4:
                    continue
                logp = F.log_softmax(out[j][mpos], dim=-1)  # 4 x V
                cid = torch.tensor(cand_ids[start + j])
                sc = logp.gather(1, cid.T).sum(0) / 4.0
                losses.append(F.cross_entropy(sc.unsqueeze(0), torch.tensor([gold])))
            if not losses:
                continue
            loss = torch.stack(losses).mean()
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            if start % 320 == 0:
                OUT.mkdir(parents=True, exist_ok=True)
                tmp = OUT / "model_fp16.tmp"
                torch.save({k: v.detach().cpu().half() for k, v in model.state_dict().items()}, tmp)
                tmp.replace(OUT / "model_fp16.pt")
            import shutil
            if shutil.disk_usage(ROOT).free < 2 * 1024 ** 3:
                raise RuntimeError("disk free below 2GB")
            if float(loss.detach()) > 3.0:
                raise RuntimeError("loss diverged > 3.0")
            if start % 320 == 0:
                print(f"ep{ep} {start}/{len(tr)} loss={float(loss.detach()):.3f} "
                      f"time={time.time()-t0:.0f}s", flush=True)
        print(f"epoch {ep+1} done {time.time()-t0:.0f}s frozen100",
              eval_frozen(model, tok, dev), flush=True)
        OUT.mkdir(parents=True, exist_ok=True)
        torch.save({k: v.detach().cpu().half() for k, v in model.state_dict().items()},
                   OUT / "model_fp16.pt")
        tok.save_pretrained(OUT)


if __name__ == "__main__":
    main()

