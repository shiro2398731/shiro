"""Stage G: frozen-100 year reading rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import year_cn  # noqa: E402


def main():
    ok = 0
    for i in range(100):
        y = 1000 + (i * 37) % 2000
        s = year_cn(y)
        ok += int(len(s) == 4 and all(ch in "零一二三四五六七八九" for ch in s))
    print(f"zh year-reading frozen100: {ok}/100")


if __name__ == "__main__":
    main()
