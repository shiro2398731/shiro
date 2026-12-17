"""Fixed 3-model probability ensemble (110M NLI, 330M NLI, local rbt6 NLI)."""
from __future__ import annotations

import pathlib
import sys

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.ocnli_train import DEV, LABEL2ID, LABELS, load_jsonl  # noqa: E402


def load_pair(name):
    tok = AutoTokenizer.from_pretrained(name)
    model = AutoModelForSequenceClassification.from_pretrained(name).eval()
    return tok, model


def main():
    pairs = [load_pair("IDEA-CCNL/Erlangshen-Roberta-110M-NLI"),
             load_pair("IDEA-CCNL/Erlangshen-Roberta-330M-NLI"),
             load_pair(str(ROOT / "data/eval/rbt3_nli"))]
    print("loaded 3 models", flush=True)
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
                            truncation=True, max_length=128, return_tensors="pt")
                with torch.no_grad():
                    p = torch.softmax(model(**batch).logits, dim=1)
                if probs is None:
                    probs = p
                    id2label = model.config.id2label
                else:
                    # map by label name, not numeric id
                    mapped = torch.zeros_like(p)
                    for src, dst in model.config.id2label.items():
                        for ref, name in id2label.items():
                            if name.lower() == dst.lower():
                                mapped[:, int(ref)] = p[:, int(src)]
                    probs = probs + mapped
            probs = probs / len(pairs)
            pred = probs.argmax(dim=1).tolist()
            for r, pid in zip(chunk, pred):
                label = id2label[pid].lower()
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
