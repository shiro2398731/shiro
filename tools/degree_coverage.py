"""Stage G: frozen-100 degree-marker surface coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import degree_marker  # noqa: E402

SUP = ["他最高。", "这是最好的办法。", "她最喜欢读书。", "最美丽的花开了。", "最后一名也要努力。"]
CMP = ["他更高。", "这个比较好。", "今天较冷。", "她比我更认真。", "还是这个好。"]
NONE = ["今天天气很好。", "他去学校了。", "我喜欢苹果。", "我们一起吃饭。", "这本书很有趣。"]


def main():
    ok = 0
    for i in range(100):
        k = i % 3
        if k == 0:
            ok += int(degree_marker(SUP[i % len(SUP)]) == "superlative")
        elif k == 1:
            ok += int(degree_marker(CMP[i % len(CMP)]) == "comparative")
        else:
            ok += int(degree_marker(NONE[i % len(NONE)]) is None)
    print(f"zh degree-marker frozen100: {ok}/100")


if __name__ == "__main__":
    main()
