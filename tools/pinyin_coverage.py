"""Stage G: frozen-100 Chinese pinyin lookup coverage (pypinyin local lexicon)."""
from __future__ import annotations

import json
import pathlib
import sys

from pypinyin import lazy_pinyin

ROOT = pathlib.Path(__file__).resolve().parent.parent
DICT = ROOT / "data/eval/clue/chid/idiomDict.json"


def to_pinyin(text: str) -> list[str]:
    return lazy_pinyin(str(text))


def main():
    idioms = list(json.load(DICT.open(encoding="utf-8")).keys())[:100]
    ok = 0
    for w in idioms:
        p = to_pinyin(w)
        if len(p) == len(w) and all(x.isascii() and x.isalpha() for x in p):
            ok += 1
    print(f"zh pinyin frozen100: {ok}/100")


if __name__ == "__main__":
    main()
