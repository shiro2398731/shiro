"""Stage G: frozen-100 Chinese clock-difference rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import clock_diff_minutes  # noqa: E402

DIG = "零一二三四五六七八九"


def cn(n: int) -> str:
    if n < 10:
        return DIG[n]
    if n == 10:
        return "十"
    if n < 20:
        return "十" + DIG[n - 10]
    return DIG[n // 10] + "十" + (DIG[n % 10] if n % 10 else "")


def clock_text(total_min: int) -> str:
    total_min %= 24 * 60
    h, m = divmod(total_min, 60)
    if h == 0:
        period, hh = "凌晨", 12
    elif h < 12:
        period, hh = "上午", h
    elif h == 12:
        period, hh = "下午", 12
    elif h < 18:
        period, hh = "下午", h - 12
    else:
        period, hh = "晚上", h - 12
    return f"{period}{cn(hh)}点{cn(m) if m else ''}{'分' if m else ''}"


def main():
    rows = []
    for i in range(100):
        start = (1 + (i * 7) % 11) * 60 + (i * 13) % 60
        if i % 2:
            start += 12 * 60
        duration = 15 + (i * 17) % 300
        a = clock_text(start)
        b = clock_text(start + duration)
        rows.append((a, b, duration))
    ok = sum(clock_diff_minutes(a, b) == d for a, b, d in rows)
    print(f"zh clock-diff frozen100: {ok}/100")


if __name__ == "__main__":
    main()
