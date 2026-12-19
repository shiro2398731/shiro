"""Stage G: frozen-100 RMB uppercase amount rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import rmb_upper_cn  # noqa: E402


def main():
    rows = [(10 + (i * 97) % 9990, None) for i in range(100)]
    ok = 0
    for n, _ in rows:
        s = rmb_upper_cn(n)
        # structural validation: ends with 元整, uses only uppercase digits/units
        ok += int(s.endswith("元整") and all(ch in "零壹贰叁肆伍陆柒捌玖拾佰仟万元整" for ch in s) and len(s) >= 3)
    examples = {1234: "壹仟贰佰叁拾肆元整", 1005: "壹仟零伍元整", 10: "壹拾元整", 0: "零元整"}
    ex_ok = all(rmb_upper_cn(k) == v for k, v in examples.items())
    print(f"zh rmb-uppercase frozen100: {ok}/100 examples_ok={ex_ok}")


if __name__ == "__main__":
    main()
