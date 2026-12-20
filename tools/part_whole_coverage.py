"""Stage G: frozen-100 part-whole relation extraction coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import extract_part_whole  # noqa: E402

PARTS = ["车轮", "书页", "苹果", "眼睛", "树叶"]
WHOLES = ["汽车", "书本", "果树", "人体", "大树"]


def main():
    ok = 0
    for i in range(100):
        p, w = PARTS[i % 5], WHOLES[(i // 5) % 5]
        if i % 3 == 0:
            text = f"{p}是{w}的一部分。"; exp = [{"part": p, "whole": w, "relation": "part_of"}]
        elif i % 3 == 1:
            text = f"{w}由{p}组成。"; exp = [{"whole": w, "part": p, "relation": "composed_of"}]
        else:
            text = f"{w}包括{p}。"; exp = [{"whole": w, "part": p, "relation": "includes"}]
        ok += int(extract_part_whole(text) == exp)
    print(f"zh part-whole frozen100: {ok}/100")


if __name__ == "__main__":
    main()
