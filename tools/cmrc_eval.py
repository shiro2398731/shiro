"""CMRC2018 frozen dev100 + internal lexical extractive baseline (EM/F1)."""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CMRC = ROOT / "data/eval/clue/cmrc2018"


def load_qas(limit=100):
    data = json.load((CMRC / "dev.json").open(encoding="utf-8"))
    out = []
    for article in data["data"]:
        for para in article["paragraphs"]:
            for qa in para["qas"]:
                out.append({"id": qa["id"], "context": para["context"],
                            "question": qa["question"],
                            "answers": qa["answers"]})
                if len(out) >= limit:
                    return out
    return out


def norm(s):
    s = (s or "").lower()
    return "".join(ch for ch in s if ch.isalnum() or "\u4e00" <= ch <= "\u9fff")


def grams(s):
    s = norm(s)
    return {s[i:i + 2] for i in range(len(s) - 1)} or set(s)


def f1(pred, gold):
    p, g = norm(pred), norm(gold)
    if not p or not g:
        return int(p == g)
    common = sum(min(p.count(ch), g.count(ch)) for ch in set(p) & set(g))
    if common == 0:
        return 0.0
    prec, rec = common / len(p), common / len(g)
    return 2 * prec * rec / (prec + rec)


def extract(context, question):
    # split into sentences, pick sentence with max question bigram overlap
    sents = [s for s in re.split(r"(?<=[。！？!?；;])", context) if s.strip()]
    if not sents:
        return ""
    qg = grams(question)
    best = max(sents, key=lambda s: len(grams(s) & qg) / max(1, len(qg)))
    best_n = norm(best)
    q = question
    # pattern heuristics for common question types
    if any(x in q for x in ("多少", "几", "几年", "多大", "多长")):
        m = re.search(r"\d+(?:\.\d+)?(?:%|年|月|日|个|人|米|公里|岁|次)?", best_n)
        if m:
            return m.group(0)
    for anchor in ("是指", "指的是", "是", "位于", "在", "叫", "名为", "由"):
        i = best_n.find(anchor)
        if i >= 0:
            tail = best_n[i + len(anchor):]
            return tail[:6]
    return best_n[:6]


def main():
    qas = load_qas(100)
    em = f = 0.0
    for qa in qas:
        pred = extract(qa["context"], qa["question"])
        gold = qa["answers"][0]["text"]
        em += norm(pred) == norm(gold)
        f += max(f1(pred, a["text"]) for a in qa["answers"])
    n = len(qas)
    print(f"cmrc frozen100 lexical baseline: EM={em}/{n}={em/n:.1%} F1={f/n:.1%}")


if __name__ == "__main__":
    main()
