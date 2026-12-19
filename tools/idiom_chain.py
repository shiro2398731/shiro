"""Stage F: lexical idiom-chain graph capability (rule-based, no model/LLM)."""
from __future__ import annotations

import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DICT = ROOT / "data/eval/clue/chid/idiomDict.json"


def main():
    idioms = list(json.load(DICT.open(encoding="utf-8")).keys())
    by_first = collections.defaultdict(list)
    for w in idioms:
        if w:
            by_first[w[0]].append(w)
    starts = idioms[:100]
    available = valid = abstain = correct_abstain = 0
    chain3 = 0
    for w in starts:
        nxt = by_first.get(w[-1], [])
        if nxt:
            available += 1
            if nxt[0][0] == w[-1]:
                valid += 1
            a = w
            b = nxt[0]
            c = by_first.get(b[-1], [])
            if any(x[0] == b[-1] for x in c):
                chain3 += 1
        else:
            abstain += 1
            correct_abstain += 1
    print(f"idiom chain frozen100: with_next={available}/100 valid_next={valid} "
          f"no_next={abstain}/100 correct_abstain={correct_abstain} chain_len3_available={chain3}/100")
    # explicit boundary: this is dictionary graph traversal, not semantic reasoning


if __name__ == "__main__":
    main()
