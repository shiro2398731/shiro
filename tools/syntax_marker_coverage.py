"""Stage G: frozen-100 syntax-marker surface coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import syntax_marker  # noqa: E402

T = {
    "ba_construction": ["我把书放在桌上。", "请把门关上。", "他把问题解决了。", "她把衣服洗了。", "先把作业写完。"],
    "bei_construction": ["杯子被打破了。", "他被老师批评了。", "树被风吹倒了。", "门被锁上了。", "她被他感动了。"],
    "shi_construction": ["他是学生。", "这是书。", "她是我的老师。", "那是一棵树。", "今天是个好日子。"],
    "you_construction": ["我有两个苹果。", "桌上有一本书。", "她有一个梦想。", "这里有很多花。", "他有一辆车。"],
}


def main():
    ok = 0
    for i in range(100):
        k = list(T)[i % 4]
        ok += int(syntax_marker(T[k][(i // 4) % len(T[k])]) == k)
    print(f"zh syntax-marker frozen100: {ok}/100")


if __name__ == "__main__":
    main()
