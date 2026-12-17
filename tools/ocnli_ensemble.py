"""Equal-probability ensemble of two pretrained Chinese NLI encoders."""
from __future__ import annotations

import os
import pathlib
import sys

MAXLEN = int(os.environ.get("NLI_MAXLEN", "128"))

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.ocnli_train import DEV, LABEL2ID, LABELS, load_jsonl  # noqa: E402

NAMES = ["IDEA-CCNL/Erlangshen-Roberta-110M-NLI",
         "IDEA-CCNL/Erlangshen-Roberta-330M-NLI"]


def main():
    pairs = []
    for name in NAMES:
        pairs.append((AutoTokenizer.from_pretrained(name),
                       AutoModelForSequenceClassification.from_pretrained(name).eval()))
        print("loaded", name, flush=True)
    for split, subset in (("dev101-1100", load_jsonl(DEV, 1100)[100:1100]),
                          ("frozen100", load_jsonl(DEV, 100))):
        valid = [r for r in subset if r.get("label") in LABEL2ID]
        per = {k: [0, 0] for k in LABELS}
        correct = 0
        for start in range(0, len(valid), 32):
            chunk = valid[start:start + 32]
            probs = None
            for tok, model in pairs:
                batch = tok([r["sentence1"] for r in chunk],
                            [r["sentence2"] for r in chunk], padding=True,
                            truncation=True, max_length=MAXLEN, return_tensors="pt")
                with torch.no_grad():
                    p = torch.softmax(model(**batch).logits, dim=1)
                probs = p if probs is None else probs + p
            probs = probs / len(pairs)
            pred = probs.argmax(dim=1).tolist()
            for r, pid in zip(chunk, pred):
                label = pairs[0][1].config.id2label[pid].lower()
                gold = r["label"]
                per[gold][1] += 1
                if label == gold:
                    correct += 1
                    per[gold][0] += 1
        print(f"{split}: {correct}/{len(valid)} = {correct/len(valid):.1%}",
              flush=True)
        print("per-class", per, flush=True)


if __name__ == "__main__":
    main()
