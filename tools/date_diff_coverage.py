"""Stage G: frozen-100 date-difference rule coverage."""
from __future__ import annotations

import datetime
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import date_diff_days  # noqa: E402


def main():
    base = datetime.date(2024, 1, 1)
    rows = []
    for i in range(100):
        a = base + datetime.timedelta(days=i * 37)
        b = a + datetime.timedelta(days=(i * 53) % 400 + 1)
        rows.append((a.isoformat(), b.isoformat(), (b - a).days))
    ok = sum(date_diff_days(a, b) == n for a, b, n in rows)
    print(f"zh date-diff frozen100: {ok}/100")


if __name__ == "__main__":
    main()
