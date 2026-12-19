"""Stage G: frozen-100 Chinese percentage arithmetic rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import percent_cn  # noqa: E402

DIG = "零一二三四五六七八九"


def cn(n: int) -> str:
    if n < 10:
        return DIG[n]
    if n < 100:
        if n == 10:
            return "十"
        if n < 20:
            return "十" + DIG[n - 10]
        return DIG[n // 10] + "十" + (DIG[n % 10] if n % 10 else "")
    h, r = divmod(n, 100)
    s = DIG[h] + "百"
    if r:
        s += ("零" if r < 10 else "") + cn(r)
    return s


def main():
    ok = 0
    for i in range(100):
        base = 10 + (i * 17) % 990
        pct = 1 + (i * 7) % 99
        text = f"{cn(base)}的百分之{cn(pct)}是多少"
        ok += int(percent_cn(text) == round(base * pct / 100, 4))
    print(f"zh percent frozen100: {ok}/100")


if __name__ == "__main__":
    main()
