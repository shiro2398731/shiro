"""Stage G: frozen-100 relative-weekday date coverage."""
from __future__ import annotations

import datetime
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import relative_date  # noqa: E402

WK = ["本周", "这周", "下周", "上周"]
DAYS = ["一", "二", "三", "四", "五", "六", "日"]
OFF = {"本周": 0, "这周": 0, "下周": 1, "上周": -1}


def main():
    bases = [datetime.date(2026, 12, 20) + datetime.timedelta(days=i * 11) for i in range(4)]
    rows = []
    for b in bases:
        monday = b - datetime.timedelta(days=b.weekday())
        for w in WK:
            for j, d in enumerate(DAYS):
                gold = (monday + datetime.timedelta(weeks=OFF[w], days=j)).isoformat()
                rows.append((f"{w}{d}", b, gold))
    rows = rows[:100]
    ok = sum(relative_date(t, b) == g for t, b, g in rows)
    print(f"zh weekday-date frozen100: {ok}/100")


if __name__ == "__main__":
    main()
