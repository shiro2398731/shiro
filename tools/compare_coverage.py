"""Stage G: frozen-100 comparative-sentence rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import compare_taller  # noqa: E402

NAME_A = ["小明", "小红", "小刚", "小丽", "阿杰"]
NAME_B = ["小华", "小芳", "小军", "小敏", "阿明"]
TEMPLATES = [
    ("{a}比{b}高", "{a}"),
    ("{a}比{b}矮", "{b}"),
    ("{a}不如{b}高", "{b}"),
    ("{a}没有{b}高", "{b}"),
    ("{a}和{b}一样高", "same"),
]


def main():
    rows = []
    for i in range(100):
        a = NAME_A[i % len(NAME_A)]
        b = NAME_B[(i // len(NAME_A)) % len(NAME_B)]
        tpl, expected = TEMPLATES[i % len(TEMPLATES)]
        rows.append((tpl.format(a=a, b=b), expected, a, b))
    ok = 0
    for text, expected, a, b in rows:
        r = compare_taller(text)
        exp = expected.format(a=a, b=b) if expected != "same" else "same"
        ok += int(r is not None and r[0] == exp)
    print(f"zh comparative frozen100: {ok}/100")


if __name__ == "__main__":
    main()
