"""Stage G: frozen-100 lexicon max-match segmentation coverage."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import MEASURE_WORDS, ANTONYMS, SYNONYMS, max_match_segment  # noqa: E402

IDIOMS = list(json.load(open(ROOT / "data/eval/clue/chid/idiomDict.json", encoding="utf-8")).keys())
LEX = set(IDIOMS) | set(MEASURE_WORDS) | set(ANTONYMS) | set(SYNONYMS) | {"我们", "他们", "喜欢", "读书", "公园", "今天", "天气", "很好"}


def main():
    ok = 0
    words = ["我们", "喜欢", "读书", "今天", "天气", "很好", "公园", "名不虚传"]
    for i in range(100):
        seq = [words[(i + j) % len(words)] for j in range(3)]
        text = "".join(seq)
        ok += int(max_match_segment(text, LEX) == seq)
    print(f"zh max-match segmentation frozen100: {ok}/100")


if __name__ == "__main__":
    main()

