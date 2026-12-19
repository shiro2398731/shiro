"""Stage G: frozen-100 Chinese clock-time rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import clock_cn, cn_to_int  # noqa: E402

DIG = "零一二三四五六七八九"


def cn(n: int) -> str:
    if n < 10:
        return DIG[n]
    if n == 10:
        return "十"
    return DIG[n // 10] + "十" + (DIG[n % 10] if n % 10 else "")


def main():
    rows = []
    for i in range(100):
        period = ("上午", "下午", "晚上", "中午")[i % 4]
        h = 1 + (i * 3) % 11
        minute_kind = ("", "半", "一刻", "三刻", f"{cn((i * 7) % 60)}分")[i % 5]
        txt = f"{period}{cn(h)}点{minute_kind}"
        hh = h
        if period in ("下午", "晚上", "中午"):
            hh += 12
        mm = {"": 0, "半": 30, "一刻": 15, "三刻": 45}.get(minute_kind, (i * 7) % 60)
        rows.append((txt, f"{hh:02d}:{mm:02d}"))
    ok = sum(clock_cn(t) == exp for t, exp in rows)
    print(f"zh clock frozen100: {ok}/100")


if __name__ == "__main__":
    main()
