"""Stage G: self-contained lexical rule baseline for CMRC2018 frozen dev100.

No encoder/LLM: retrieve the context sentence with highest question char-bigram
overlap, then return the longest common substring with the question, else a
short leading snippet. Reports EM/F1; this is a diagnostic, not a strong reader.
"""
from __future__ import annotations

import collections
import json
import pathlib
import re
import sys


ROOT = pathlib.Path(__file__).resolve().parent.parent
DEV = ROOT / "data/eval/clue/cmrc2018/dev.json"


def norm(s):
    s = str(s).lower()
    return "".join(ch for ch in s if ch.isalnum() or "\u4e00" <= ch <= "\u9fff")


def score(pred, gold):
    p, g = list(norm(pred)), list(norm(gold))
    if not p or not g:
        return int(p == g), 0.0
    common = collections.Counter(p) & collections.Counter(g)
    same = sum(common.values())
    if same == 0:
        return 0, 0.0
    prec, rec = same / len(p), same / len(g)
    return int(norm(pred) == norm(gold)), 2 * prec * rec / (prec + rec)


def longest_common(a, b):
    a, b = norm(a), norm(b)
    best = ""
    for i in range(len(a)):
        for j in range(i + 1, len(a) + 1):
            if a[i:j] in b and j - i > len(best):
                best = a[i:j]
    return best


def main():
    data = json.load(DEV.open(encoding="utf-8"))["data"]
    qs = []
    for art in data:
        for p in art["paragraphs"]:
            for q in p["qas"]:
                qs.append((p["context"], q["question"], q["answers"][0]["text"]))
                if len(qs) >= 100:
                    break
            if len(qs) >= 100:
                break
        if len(qs) >= 100:
            break
    em = f1sum = 0.0
    for ctx, q, gold in qs:
        sents = [x for x in re.split(r"(?<=[。！？!?])", ctx) if x.strip()]
        qg = {q[i:i + 2] for i in range(len(q) - 1)}
        best = max(sents, key=lambda s: sum(1 for i in range(len(s) - 1) if s[i:i + 2] in qg))
        cand = longest_common(q, best)
        if len(cand) < 2:
            cand = best[:8]
        e, f = score(cand, gold)
        em += e; f1sum += f
    print(f"CMRC rule reader frozen100: EM={em:.0f}% F1={f1sum:.1f}% (self-contained diagnostic)")


if __name__ == "__main__":
    main()
