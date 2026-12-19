"""Stage G: frozen-100 lexical similarity/duplicate rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import char_jaccard  # noqa: E402

A = ["今天天气很好", "他正在认真读书", "这个苹果很甜", "我们明天去公园", "她喜欢听音乐"]
B = ["明天去公园玩", "一个苹果非常甜", "喜欢听歌", "认真读书的学生", "天气真好呀"]


def main():
    rows = []
    for i in range(100):
        a = A[i % len(A)]
        if i % 2:
            b = a  # duplicate
            exp = 1
        else:
            b = B[(i // 2) % len(B)]
            exp = 0
        rows.append((a, b, exp))
    ok = sum((char_jaccard(a, b) >= 0.8) == bool(exp) for a, b, exp in rows)
    print(f"zh lexical-duplicate frozen100: {ok}/100")


if __name__ == "__main__":
    main()
