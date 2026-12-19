"""Stage G: frozen-100 Chinese numeric-comparison rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import compare_numbers_cn  # noqa: E402

DIG = "零一二三四五六七八九"


def cn(n: int) -> str:
    if n < 10:
        return DIG[n]
    if n == 10:
        return "十"
    return DIG[n // 10] + "十" + (DIG[n % 10] if n % 10 else "")


def main():
    ok = 0
    rows = []
    for i in range(100):
        a, b = 1 + (i * 11) % 40, 1 + (i * 7) % 40
        if i % 2:
            text = f"{cn(a)}和{cn(b)}哪个大"
            exp = "first" if a > b else ("second" if b > a else "same")
            r = compare_numbers_cn(text)
            ok += int(r is not None and r[0] == exp)
        else:
            text = f"{cn(a)}比{cn(b)}大吗"
            r = compare_numbers_cn(text)
            ok += int(r is (a > b))
        rows.append(text)
    print(f"zh numeric-comparison frozen100: {ok}/100")


if __name__ == "__main__":
    main()
