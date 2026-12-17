"""Zero-shot/fixed pretrained Chinese NLI encoder evaluation (non-generative)."""
from __future__ import annotations

import os
import pathlib
import sys

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.ocnli_train import DEV, LABEL2ID, LABELS, load_jsonl  # noqa: E402

NAME = os.environ.get(
    "NLI_PRETRAINED", "IDEA-CCNL/Erlangshen-Roberta-110M-NLI")


def main():
    tok = AutoTokenizer.from_pretrained(NAME)
    model = AutoModelForSequenceClassification.from_pretrained(NAME)
    model.eval()
    print("id2label", model.config.id2label, flush=True)
    for name, subset in (("dev101-1100", load_jsonl(DEV, 1100)[100:1100]),
                         ("frozen100", load_jsonl(DEV, 100))):
        valid = [r for r in subset if r.get("label") in LABEL2ID]
        correct = 0
        per = {k: [0, 0] for k in LABELS}
        for start in range(0, len(valid), 32):
            chunk = valid[start:start + 32]
            batch = tok([r["sentence1"] for r in chunk],
                        [r["sentence2"] for r in chunk], padding=True,
                        truncation=True, max_length=128, return_tensors="pt")
            with torch.no_grad():
                pred = model(**batch).logits.argmax(dim=1).tolist()
            for r, p in zip(chunk, pred):
                label = model.config.id2label[p].lower()
                gold = r["label"]
                per[gold][1] += 1
                if label == gold:
                    correct += 1
                    per[gold][0] += 1
        print(f"{name}: {correct}/{len(valid)} = {correct/len(valid):.1%}",
              flush=True)
        print("per-class", per, flush=True)


if __name__ == "__main__":
    main()
