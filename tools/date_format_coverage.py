"""Stage G: frozen-100 date-format normalization coverage."""
from __future__ import annotations

import datetime
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import normalize_date_any  # noqa: E402


def main():
    ok = 0
    for i in range(100):
        d = datetime.date(2020, 1, 1) + datetime.timedelta(days=i * 29)
        style = i % 4
        if style == 0:
            t = f"{d.year}年{d.month}月{d.day}日"
        elif style == 1:
            t = f"{d.year}/{d.month:02d}/{d.day:02d}"
        elif style == 2:
            t = f"{d.year}.{d.month:02d}.{d.day:02d}"
        else:
            t = d.isoformat()
        ok += int(normalize_date_any(t) == d.isoformat())
    print(f"zh date-format frozen100: {ok}/100")


if __name__ == "__main__":
    main()
