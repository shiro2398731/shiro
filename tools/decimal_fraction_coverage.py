"""Stage G: frozen-100 Chinese decimal/fraction rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import decimal_cn, fraction_cn  # noqa: E402

DIG = "零一二三四五六七八九"


def main():
    ok = 0
    for i in range(100):
        if i % 2 == 0:
            ip = 1 + (i * 7) % 30
            digits = f"{1 + i % 9}{i % 10}"
            text = f"{''.join(DIG[int(c)] for c in str(ip))}点{''.join(DIG[int(c)] for c in digits)}"
            exp = float(f"{ip}.{digits}")
            ok += int(decimal_cn(text) == exp)
        else:
            num, den = 1 + i % 9, 10 + i % 9
            # simple Chinese for 1-9 and 10-18
            def c(n):
                return DIG[n] if n < 10 else "十" + (DIG[n - 10] if n > 10 else "")
            text = f"{c(den)}分之{c(num)}"
            ok += int(abs(fraction_cn(text) - num / den) < 1e-9)
    print(f"zh decimal/fraction frozen100: {ok}/100")


if __name__ == "__main__":
    main()
