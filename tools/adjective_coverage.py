"""Stage G: frozen-100 adjective lexicon detection coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import ADJECTIVES, adjectives_in  # noqa: E402

A = sorted(ADJECTIVES, key=len, reverse=True)


def main():
    ok = sum(A[i % len(A)] in adjectives_in(f"这个很{A[i % len(A)]}。") for i in range(100))
    print(f"zh adjective-lexicon frozen100: {ok}/100")


if __name__ == "__main__":
    main()
