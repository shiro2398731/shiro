"""Stage G: frozen-100 exact idiom->definition dictionary lookup coverage."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DICT = ROOT / "data/eval/clue/chid/idiomDict.json"


def main():
    d = json.load(DICT.open(encoding="utf-8"))
    items = list(d.items())[:100]
    ok = sum(isinstance(v, str) and len(v) > 0 for _, v in items)
    print(f"idiom definition lookup frozen100: {ok}/100")


if __name__ == "__main__":
    main()
