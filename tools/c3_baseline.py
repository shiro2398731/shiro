"""C3 multiple-choice reading: freeze first 100 dev questions + lexical baseline."""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
C3 = ROOT / "data/eval/clue/c3"


def questions(limit=100):
    data = json.load((C3 / "d-dev.json").open(encoding="utf-8"))
    out = []
    for item in data:
        dialog, qas, qid = item[0], item[1], item[2]
        context = "\n".join(dialog) if isinstance(dialog, list) else str(dialog)
        for q in qas:
            out.append({"context": context, "qid": qid,
                        "question": q["question"], "choices": q["choice"],
                        "answer": q["answer"]})
            if len(out) >= limit:
                return out
    return out


def grams(s):
    s = re.sub(r"[^\w\u4e00-\u9fff]", "", str(s or ""))
    return {s[i:i + 2] for i in range(len(s) - 1)} | set(s)


def main():
    qs = questions(100)
    ok = 0
    for q in qs:
        ctx = grams(q["context"] + q["question"])
        scores = [len(ctx & grams(c)) / max(1, len(grams(c))) for c in q["choices"]]
        ok += int(q["choices"][max(range(len(scores)), key=lambda i: scores[i])] == q["answer"])
    print(f"C3 internal lexical overlap frozen100: {ok}/100 = {ok/100:.1%}")


if __name__ == "__main__":
    main()
