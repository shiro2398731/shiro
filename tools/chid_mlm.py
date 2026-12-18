"""CHID with Chinese idiom MLM scores as language input (non-generative BERT)."""
from __future__ import annotations

import json
import pathlib
import re
import sys

import torch
from transformers import AutoModelForMaskedLM, AutoTokenizer

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHID = ROOT / "data/eval/clue/chid"
NAME = "mmdjiji/bert-chinese-idioms"
PLACE = re.compile(r"#idiom\d+#")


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


def main():
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(NAME)
    model = AutoModelForMaskedLM.from_pretrained(NAME).eval()
    ex = examples("dev", 100)
    correct = 0
    for ctx, cands, gold in ex:
        text = PLACE.sub("[MASK][MASK][MASK][MASK]", ctx)
        b = tok(text, return_tensors="pt", truncation=True, max_length=512)
        with torch.no_grad():
            logits = model(**b).logits[0]
        ids = b["input_ids"][0].tolist()
        mpos = [i for i, x in enumerate(ids) if x == tok.mask_token_id][:4]
        scores = []
        for c in cands:
            cids = tok(c, add_special_tokens=False)["input_ids"]
            sc = 0.0
            for k, tid in enumerate(cids[:len(mpos)]):
                sc += float(torch.log_softmax(logits[mpos[k]], dim=-1)[tid])
            scores.append(sc)
        if int(torch.tensor(scores).argmax()) == gold:
            correct += 1
    print(f"CHID MLM-only frozen100: {correct}/100 = {correct/100:.1%}")


if __name__ == "__main__":
    main()
