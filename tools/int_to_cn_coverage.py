"""Stage G: frozen-100 integer -> Chinese reading rule coverage (0-9999)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import cn_to_int, int_to_cn  # noqa: E402


def main():
    ok = 0
    for i in range(100):
        n = (i * 97) % 10000
        s = int_to_cn(n)
        ok += int(cn_to_int(s) == n)
    print(f"zh int-to-cn frozen100: {ok}/100")


if __name__ == "__main__":
    main()
