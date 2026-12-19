"""Stage G: frozen-100 regex slot-extraction (date/amount/percent) coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import extract_slots  # noqa: E402


def main():
    ok = 0
    for i in range(100):
        date = f"2026-{1 + i % 12:02d}-{1 + i % 28:02d}"
        amount = f"{1 + i * 7 % 999}元"
        pct = f"{1 + i * 3 % 99}%"
        text = f"{date}，价格{amount}，上涨{pct}。"
        s = extract_slots(text)
        ok += int(s["dates"] == [date] and s["amounts"] == [amount] and s["percents"] == [pct])
    print(f"zh slot-extraction frozen100: {ok}/100")


if __name__ == "__main__":
    main()
