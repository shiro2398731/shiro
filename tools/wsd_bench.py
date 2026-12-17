"""Held-out3: context word-sense disambiguation with COW synsets."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.word_senses import resolve  # noqa: E402

CASES = [
    ("打", "他在拨号", "00790308-v"),
    ("打", "打击敌人", "01400044-v"),
    ("打", "一打鸡蛋", "13746785-n"),
    ("看", "阅读一本书", "00625119-v"),
    ("看", "盯住那个点", "02167052-v"),
    ("开", "骑上车", "02742232-v"),
    ("开", "把门打开", "01346003-v"),
    ("看", "观看比赛", "02150510-v"),
]


ALSO = {"02150510-v": {"02150948-v"},
        "02150948-v": {"02150510-v"}}


def run() -> dict:
    rows = []
    for word, context, expected in CASES:
        synset, score, lemmas = resolve(word, context)
        ok = synset == expected or synset in ALSO.get(expected, set())
        rows.append({"word": word, "context": context,
                     "expected": expected, "got": synset,
                     "score": score, "ok": ok})
    return {"total": len(rows), "pass": sum(1 for r in rows if r["ok"]),
            "rows": rows}


def main() -> int:
    r = run()
    print(f"wsd held-out3: {r['pass']}/{r['total']}")
    for row in r["rows"]:
        print(row["word"], row["context"], "->", row["got"],
              "OK" if row["ok"] else "FAIL")
    return 0


if __name__ == "__main__":
    sys.exit(main())
