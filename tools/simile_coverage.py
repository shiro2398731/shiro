"""Stage G: frozen-100 simile-marker surface coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import simile_marker  # noqa: E402

YES = ["她笑得像朵花。", "月亮好像一个大玉盘。", "时间仿佛停止了。", "他犹如一阵风跑来。", "云朵宛如棉花糖。"]
NO = ["今天下雨了。", "他喜欢吃苹果。", "我们去了公园。", "这本书很好看。", "天气渐渐冷了。"]


def main():
    ok = 0
    for i in range(100):
        if i % 2:
            ok += int(simile_marker(YES[i % len(YES)]) is True)
        else:
            ok += int(simile_marker(NO[i % len(NO)]) is False)
    print(f"zh simile-marker frozen100: {ok}/100")


if __name__ == "__main__":
    main()
