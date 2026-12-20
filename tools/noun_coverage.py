"""Stage G: frozen-100 noun lexicon detection coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import MEASURE_WORDS, nouns_in  # noqa: E402

NOUNS = list(MEASURE_WORDS)[:100]


def main():
    ok = 0
    for i in range(100):
        n = NOUNS[i]
        ok += int(n in nouns_in(f"这里有{n}。"))
    print(f"zh noun-lexicon frozen100: {ok}/100")


if __name__ == "__main__":
    main()
