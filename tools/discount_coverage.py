"""Stage G: frozen-100 Chinese discount arithmetic rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import cn_to_int, discount_cn  # noqa: E402

DIG = "零一二三四五六七八九"


def cn(n: int) -> str:
    if n < 10:
        return DIG[n]
    if n < 100:
        if n == 10:
            return "十"
        return DIG[n // 10] + "十" + (DIG[n % 10] if n % 10 else "")
    h, r = divmod(n, 100)
    s = DIG[h] + "百"
    if r:
        s += ("零" if r < 10 else "") + cn(r)
    return s


def main():
    rows = []
    for i in range(100):
        price = 10 + (i * 13) % 99
        if i % 2:
            d = 1 + i % 9
            text = f"原价{cn(price)}元打{cn(d)}折"
            exp = round(price * d / 10, 2)
        else:
            d = 11 + (i * 7) % 89
            # use Chinese digits for 2-digit discount (e.g. 八五折)
            ds = DIG[d // 10] + DIG[d % 10]
            text = f"原价{cn(price)}元打{ds}折"
            exp = round(price * d / 100, 2)
        rows.append((text, exp))
    ok = sum(discount_cn(t) == y for t, y in rows)
    print(f"zh discount frozen100: {ok}/100")


if __name__ == "__main__":
    main()
