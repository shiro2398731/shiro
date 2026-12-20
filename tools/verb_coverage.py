"""Stage G: frozen-100 verb lexicon detection coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import VERBS, verbs_in  # noqa: E402

VS = sorted(VERBS, key=len, reverse=True)


def main():
    ok = sum(VS[i % len(VS)] in verbs_in(f"他们{VS[i % len(VS)]}了。") for i in range(100))
    print(f"zh verb-lexicon frozen100: {ok}/100")


if __name__ == "__main__":
    main()
