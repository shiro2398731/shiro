"""Stage G: frozen-100 Chinese unit-conversion rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import convert_unit_cn  # noqa: E402

DIG = "零一二三四五六七八九"
PAIRS = [("千米", "米", 1000), ("米", "厘米", 100), ("米", "毫米", 1000), ("厘米", "毫米", 10),
         ("千克", "克", 1000), ("吨", "千克", 1000), ("小时", "分钟", 60), ("分钟", "秒", 60),
         ("小时", "秒", 3600)]


def cn(n: int) -> str:
    if n < 10:
        return DIG[n]
    if n == 10:
        return "十"
    return DIG[n // 10] + "十" + (DIG[n % 10] if n % 10 else "")


def main():
    ok = 0
    for i in range(100):
        src, dst, f = PAIRS[i % len(PAIRS)]
        n = 1 + (i * 3) % 99
        text = f"{cn(n)}{src}等于多少{dst}"
        ok += int(convert_unit_cn(text) == n * f)
    print(f"zh unit-conversion frozen100: {ok}/100")


if __name__ == "__main__":
    main()
