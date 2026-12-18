"""CHID idiom cloze: frozen dev100 + internal lexical definition-overlap baseline."""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHID = ROOT / "data/eval/clue/chid"
PLACE = re.compile(r"#idiom\d+#")


def load(split):
    rows = [json.loads(l) for l in (CHID / f"{split}.json").open(encoding="utf-8") if l.strip()]
    ans = json.load((CHID / f"{split}_answer.json").open(encoding="utf-8"))
    return rows, ans


def examples(limit=100):
    rows, ans = load("dev")
    out = []
    for r in rows:
        for ci, content in enumerate(r["content"]):
            for m in PLACE.finditer(content):
                key = m.group(0)
                if key not in ans:
                    continue
                ctx = content[max(0, m.start() - 120):m.end() + 120]
                ctx = PLACE.sub("□", ctx)
                out.append({"context": ctx, "candidates": r["candidates"],
                            "gold": ans[key], "key": key})
                if len(out) >= limit:
                    return out
    return out


def grams(s):
    s = PLACE.sub("", s)
    return {s[i:i + 2] for i in range(len(s) - 1)}


def main():
    ex = examples(100)
    d = json.load((CHID / "idiomDict.json").open(encoding="utf-8"))
    ok = 0
    for e in ex:
        cg = grams(e["context"])
        scores = []
        for cand in e["candidates"]:
            dg = grams(d.get(cand, ""))
            scores.append(len(cg & dg) / max(1, len(dg)))
        pred = max(range(len(scores)), key=lambda i: scores[i])
        ok += int(pred == e["gold"])
    print(f"chid frozen100 lexical-definition baseline: {ok}/{len(ex)} = {ok/len(ex):.1%}")


if __name__ == "__main__":
    main()
