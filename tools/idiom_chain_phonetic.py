"""Stage G: homophone (pinyin) idiom-chain graph coverage, rule-based."""
from __future__ import annotations

import collections
import json
import pathlib
import sys

from pypinyin import lazy_pinyin

ROOT = pathlib.Path(__file__).resolve().parent.parent
DICT = ROOT / "data/eval/clue/chid/idiomDict.json"


def first_py(w: str) -> str:
    return lazy_pinyin(w[0])[0]


def last_py(w: str) -> str:
    return lazy_pinyin(w[-1])[0]


def main():
    idioms = list(json.load(DICT.open(encoding="utf-8")).keys())
    by_first = collections.defaultdict(list)
    for w in idioms:
        if w:
            by_first[first_py(w)].append(w)
    starts = idioms[:100]
    available = valid = chain3 = 0
    for w in starts:
        nxt = by_first.get(last_py(w), [])
        if nxt:
            available += 1
            if first_py(nxt[0]) == last_py(w):
                valid += 1
            b = nxt[0]
            if by_first.get(last_py(b)):
                chain3 += 1
    print(f"idiom phonetic chain frozen100: with_next={available} valid={valid} chain_len3_available={chain3}")


if __name__ == "__main__":
    main()
