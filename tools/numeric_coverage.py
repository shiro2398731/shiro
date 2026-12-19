"""Stage F: frozen-100 Chinese date/number rule coverage (self-contained)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import cn_to_int, normalize_date, negation_count  # noqa: E402

DIG = "零一二三四五六七八九"


def cn_year(y: int) -> str:
    return "".join(DIG[int(c)] for c in str(y))


def cn_small(n: int) -> str:
    # 1..31 for month/day
    if n < 10:
        return DIG[n]
    if n == 10:
        return "十"
    if n < 20:
        return "十" + DIG[n - 10]
    tens, ones = divmod(n, 10)
    return DIG[tens] + "十" + (DIG[ones] if ones else "")


def main():
    dates = []
    for i in range(100):
        y = 1901 + i * 3 % 200
        m = 1 + i * 7 % 12
        d = 1 + i * 11 % 28
        dates.append((f"{cn_year(y)}年{cn_small(m)}月{cn_small(d)}日", f"{y:04d}-{m:02d}-{d:02d}"))
    ok_date = sum(normalize_date(x) == y for x, y in dates)
    nums = [(cn_small(i), i) for i in range(100)]
    ok_num = sum(cn_to_int(x) == y for x, y in nums)
    neg = [("不高", 1), ("没有意见", 1), ("不得不来", 2), ("明天会好", 0),
           ("无人知晓", 1), ("勿扰", 1), ("莫急", 1), ("未完成", 1)]
    ok_neg = sum((negation_count(x) > 0) == (y > 0) for x, y in neg)
    print(f"zh date frozen100={ok_date}/100 number0-99={ok_num}/100 negation_smoke={ok_neg}/{len(neg)}")


if __name__ == "__main__":
    main()
