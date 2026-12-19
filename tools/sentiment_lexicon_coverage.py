"""Stage G: frozen-100 sentiment lexicon rule baseline."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import sentiment_lexicon_rule  # noqa: E402

POS = ["这个产品很好。", "我很喜欢这本书。", "服务很满意。", "天气温暖舒服。", "体验非常精彩。", "服务不差。"]
NEG = ["这个产品很差。", "我很讨厌这种服务。", "很失望。", "天气糟糕透了。", "体验非常痛苦。", "这个产品不好。"]


def main():
    ok = 0
    for i in range(100):
        if i % 2:
            ok += int(sentiment_lexicon_rule(POS[i % len(POS)]) == "positive")
        else:
            ok += int(sentiment_lexicon_rule(NEG[i % len(NEG)]) == "negative")
    print(f"zh sentiment-lexicon frozen100: {ok}/100")


if __name__ == "__main__":
    main()
