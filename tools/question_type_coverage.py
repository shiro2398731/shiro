"""Stage G: frozen-100 question-type rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import question_type  # noqa: E402

T = {
    "time": ["什么时候出发？", "会议几点开始？", "你哪一年出生？", "要多久？", "今天几号？"],
    "place": ["你在哪里？", "学校在什么地方？", "他去哪儿了？", "书在哪里？", "这是哪里？"],
    "person": ["他是谁？", "哪位是你的老师？", "这是什么人？", "谁来了？", "谁在说话？"],
    "reason": ["为什么迟到？", "为何不去？", "你因为什么难过？", "为什么会这样？", "为何下雨？"],
    "manner": ["这个怎么做？", "你怎样去学校？", "如何解决？", "怎么打开？", "怎样学习？"],
    "quantity": ["多少钱？", "你有几个苹果？", "他几岁？", "去过几次？", "这条路多长？"],
}


def main():
    ok = 0
    for i in range(100):
        k = list(T)[i % 6]
        ok += int(question_type(T[k][(i // 6) % len(T[k])]) == k)
    print(f"zh question-type frozen100: {ok}/100")


if __name__ == "__main__":
    main()
