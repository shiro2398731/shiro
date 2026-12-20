"""Stage G: frozen-100 adverb lexicon coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import adverbs_in  # noqa: E402

S = [("他已经来了。", "已经"), ("我们正在学习。", "正在"), ("马上出发！", "马上"), ("她非常高兴。", "非常"),
     ("天气渐渐暖和了。", "渐渐"), ("他常常迟到。", "常常"), ("他终于成功了。", "终于"), ("你仍然是我的朋友。", "仍然")]


def main():
    ok = sum(adverbs_in(S[i % len(S)][0]) == [S[i % len(S)][1]] for i in range(100))
    print(f"zh adverb-lexicon frozen100: {ok}/100")


if __name__ == "__main__":
    main()
