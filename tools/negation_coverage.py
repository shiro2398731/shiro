"""Stage F: internal negation-count rule coverage on frozen synthetic 100."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import negation_count  # noqa: E402

NEG = ["不", "没", "未", "别", "无"]


def main():
    rows = []
    for i in range(100):
        k = i % 4
        words = [NEG[(i + j) % len(NEG)] + "愿意" for j in range(k)]
        sent = ("他" + "".join(words) + "去") if k else ("他愿意去" if i % 2 else "他去")
        rows.append((sent, k))
    ok = sum(int(negation_count(s) == k) for s, k in rows)
    print(f"zh negation frozen100: {ok}/100")


if __name__ == "__main__":
    main()
