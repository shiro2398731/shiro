"""Stage G: frozen-100 Chinese number-sequence sorting rule coverage."""
from __future__ import annotations

import random
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import int_to_cn, sort_cn_numbers  # noqa: E402


def main():
    ok = 0
    for i in range(100):
        nums = [(i * 7 + j * 13) % 100 for j in range(4)]
        texts = [int_to_cn(n) for n in nums]
        random.Random(i).shuffle(texts)
        expected = [int_to_cn(n) for n in sorted(nums)]
        ok += int(sort_cn_numbers("、".join(texts)) == expected)
    print(f"zh number-sort frozen100: {ok}/100")


if __name__ == "__main__":
    main()
