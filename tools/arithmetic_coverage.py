"""Stage G: frozen-100 Chinese-number arithmetic rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import arithmetic_cn, cn_to_int  # noqa: E402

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
        a = 1 + (i * 7) % 9
        b = 1 + (i * 5) % 9
        kind = i % 4
        if kind == 0:
            rows.append((f"{cn(a)}加{cn(b)}等于几", a + b))
        elif kind == 1:
            rows.append((f"{cn(a + b)}减{cn(b)}等于几", a))
        elif kind == 2:
            rows.append((f"{cn(a)}乘{cn(b)}等于几", a * b))
        else:
            rows.append((f"{cn(a * b)}除以{cn(b)}等于几", a))
    ok = sum(arithmetic_cn(t) == y for t, y in rows)
    print(f"zh arithmetic frozen100: {ok}/100")


if __name__ == "__main__":
    main()

