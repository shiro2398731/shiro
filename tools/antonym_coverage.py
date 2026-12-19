"""Stage G: frozen-100 antonym lexicon coverage (both directions of 50 pairs)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import ANTONYM_PAIRS, antonym  # noqa: E402


def main():
    rows = []
    for a, b in ANTONYM_PAIRS:
        rows += [(a, b), (b, a)]
    rows = rows[:100]
    ok = sum(antonym(x) == y for x, y in rows)
    print(f"zh antonym lexicon frozen100: {ok}/100")


if __name__ == "__main__":
    main()
