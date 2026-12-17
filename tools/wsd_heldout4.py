"""Held-out4 WSD: new contexts for ambiguous words, no tuning."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.word_senses import resolve  # noqa: E402

CASES = [
    ("打", "他们在拨电话", "00790308-v"),
    ("打", "以拳重击对手", "00134780-n"),
    ("看", "抬头望天", "02130524-v"),
    ("看", "仔细阅读", "00625119-v"),
    ("开", "把门开启", "00383390-n"),
    ("抹", "拿抹布擦桌子", "01249724-v"),
]


def run() -> dict:
    rows = []
    for word, context, expected in CASES:
        synset, score, lemmas = resolve(word, context)
        rows.append({"word": word, "context": context,
                     "expected": expected, "got": synset,
                     "score": score, "ok": synset == expected})
    return {"total": len(rows), "pass": sum(1 for r in rows if r["ok"]),
            "rows": rows}


if __name__ == "__main__":
    r = run()
    print(f"wsd held-out4: {r['pass']}/{r['total']}")
    for row in r["rows"]:
        print(row["word"], row["context"], "->", row["got"],
              "OK" if row["ok"] else "FAIL")
