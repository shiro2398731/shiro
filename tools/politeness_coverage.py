"""Stage G: frozen-100 politeness/directness surface coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import politeness_marker  # noqa: E402

POLITE = ["请帮我一下。", "麻烦你关上门。", "能否帮我看看？", "可以帮我拿一下吗？", "拜托了。", "劳驾让一让。"]
DIRECT = ["你必须马上做完。", "立刻过来！", "马上出发！", "不许说话！", "给我倒杯水。", "赶紧走！"]


def main():
    ok = 0
    for i in range(100):
        rows = POLITE if i % 2 else DIRECT
        exp = "polite" if i % 2 else "direct"
        ok += int(politeness_marker(rows[i % len(rows)]) == exp)
    print(f"zh politeness-marker frozen100: {ok}/100")


if __name__ == "__main__":
    main()
