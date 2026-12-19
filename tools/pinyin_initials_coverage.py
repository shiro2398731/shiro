"""Stage G: frozen-100 pinyin-initials lookup coverage."""
from __future__ import annotations

import json
import pathlib
import sys

from pypinyin import lazy_pinyin

ROOT = pathlib.Path(__file__).resolve().parent.parent
DICT = ROOT / "data/eval/clue/chid/idiomDict.json"


def initials(text: str) -> str:
    return "".join(p[0] for p in lazy_pinyin(str(text)) if p)


def main():
    idioms = list(json.load(DICT.open(encoding="utf-8")).keys())[:100]
    ok = 0
    for w in idioms:
        s = initials(w)
        ok += int(len(s) == len(w) and s.isascii() and s.isalpha() and s.islower())
    print(f"zh pinyin-initials frozen100: {ok}/100")


if __name__ == "__main__":
    main()
