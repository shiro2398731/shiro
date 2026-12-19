"""Stage G: frozen-100 comparative-chain transitive-closure rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import tallest_from_chain  # noqa: E402

NAMES = ["小明", "小红", "小刚", "小丽", "阿杰", "小华", "小芳", "小军", "小敏", "阿明"]


def main():
    rows = []
    for i in range(100):
        k = 3 + (i % 2)  # chain of 3 or 4 names
        names = [NAMES[(i + j) % len(NAMES)] for j in range(k)]
        clauses = [f"{names[j]}比{names[j+1]}高" for j in range(k - 1)]
        text = "，".join(clauses) + "，谁最高？"
        rows.append((text, names[0]))
    ok = sum(tallest_from_chain(t) == exp for t, exp in rows)
    print(f"zh comparative-chain frozen100: {ok}/100")


if __name__ == "__main__":
    main()
