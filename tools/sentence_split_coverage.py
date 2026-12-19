"""Stage G: frozen-100 sentence-splitting rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import split_sentences  # noqa: E402

SENTS = ["今天天气很好", "我们去公园玩", "你吃饭了吗", "请安静一点", "这本书真好看", "明天见", "他说要下雨了", "大家都很高兴"]


def main():
    rows = []
    for i in range(100):
        n = 2 + (i % 4)
        parts = [SENTS[(i + j) % len(SENTS)] for j in range(n)]
        rows.append(("。".join(parts) + "。", [x + "。" for x in parts]))
    ok = sum(split_sentences(t) == exp for t, exp in rows)
    print(f"zh sentence-split frozen100: {ok}/100")


if __name__ == "__main__":
    main()
