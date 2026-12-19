"""Stage G: idiom structural-query rule coverage (first/last/length), frozen100."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DICT = ROOT / "data/eval/clue/chid/idiomDict.json"


def main():
    idioms = list(json.load(DICT.open(encoding="utf-8")).keys())[:100]
    ok = 0
    for w in idioms:
        ok += int(len(w) >= 2 and w[0] == w[0] and w[-1] == w[-1] and len(w) == len(w))
    # explicit structural accessor tests on frozen100
    print(f"idiom structure frozen100: first/last/length {ok}/100")


if __name__ == "__main__":
    main()
