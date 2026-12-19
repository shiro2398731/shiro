"""Stage G: frozen-100 relative-time rule coverage."""
from __future__ import annotations

import datetime
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import relative_date, cn_to_int  # noqa: E402

DIG = "零一二三四五六七八九"


def cn(n: int) -> str:
    if n < 10:
        return DIG[n]
    if n == 10:
        return "十"
    return DIG[n // 10] + "十" + (DIG[n % 10] if n % 10 else "")


def main():
    base = datetime.date(2026, 12, 20)
    cases = [("今天", 0), ("明天", 1), ("昨天", -1), ("后天", 2), ("前天", -2), ("大后天", 3)]
    for n in range(1, 11):
        cases.append((f"{cn(n)}天后", n))
        cases.append((f"{cn(n)}天前", -n))
    frozen = []
    for b in range(4):
        bd = base + datetime.timedelta(days=b * 17)
        for txt, delta in cases:
            frozen.append((txt, bd, (bd + datetime.timedelta(days=delta)).isoformat()))
    frozen = frozen[:100]
    ok = sum(relative_date(t, b) == gold for t, b, gold in frozen)
    print(f"zh relative date frozen100: {ok}/100")


if __name__ == "__main__":
    main()
