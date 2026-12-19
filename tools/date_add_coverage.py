"""Stage G: frozen-100 date add/subtract days rule coverage."""
from __future__ import annotations

import datetime
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import date_add_days  # noqa: E402


def main():
    base = datetime.date(2024, 1, 1)
    ok = 0
    for i in range(100):
        d = base + datetime.timedelta(days=i * 37)
        delta = (i * 53) % 500 - 250
        exp = (d + datetime.timedelta(days=delta)).isoformat()
        ok += int(date_add_days(d.isoformat(), delta) == exp)
    print(f"zh date-add frozen100: {ok}/100")


if __name__ == "__main__":
    main()
