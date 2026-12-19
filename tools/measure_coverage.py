"""Internal Chinese measure-word lookup coverage (rule lexicon, not reasoning)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.zh_rules import MEASURE_WORDS, measure_word  # noqa: E402


def main():
    items = list(MEASURE_WORDS.items())[:100]
    ok = sum(measure_word(n) == m for n, m in items)
    print(f"zh measure-word lexicon frozen={len(items)}: {ok}/{len(items)}")


if __name__ == "__main__":
    main()
