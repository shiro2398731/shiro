"""Stage G: frozen-100 ISO date -> Chinese weekday rule coverage."""
from __future__ import annotations

import datetime
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import weekday_cn  # noqa: E402


def main():
    start = datetime.date(2000, 2, 28)
    ok = 0
    for i in range(100):
        d = start + datetime.timedelta(days=i * 97)
        exp = "一二三四五六日"[d.weekday()]
        ok += weekday_cn(d.isoformat()) == exp
    print(f"zh weekday frozen100: {ok}/100")


if __name__ == "__main__":
    main()
