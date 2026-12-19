"""Stage G: frozen-100 synonym lexicon coverage (both directions of 50 pairs)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import SYNONYM_PAIRS, synonym  # noqa: E402


def main():
    rows = []
    for a, b in SYNONYM_PAIRS:
        rows += [(a, b), (b, a)]
    rows = rows[:100]
    ok = sum(synonym(x) == y for x, y in rows)
    print(f"zh synonym lexicon frozen100: {ok}/100")


if __name__ == "__main__":
    main()
