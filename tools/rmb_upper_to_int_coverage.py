"""Stage G: frozen-100 RMB uppercase -> integer rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import rmb_upper_cn, rmb_upper_to_int  # noqa: E402


def main():
    ok = 0
    for i in range(100):
        n = 1 + (i * 97) % 9999
        ok += int(rmb_upper_to_int(rmb_upper_cn(n)) == n)
    print(f"zh rmb-uppercase-to-int frozen100: {ok}/100")


if __name__ == "__main__":
    main()
