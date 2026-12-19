"""Stage G: frozen-100 discourse-marker (surface relation) coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import discourse_type  # noqa: E402


def main():
    templates = {
        "cause": ["因为下雨，所以他没来。", "由于生病，她请了假。", "天气很冷，因此我们没出门。", "因为堵车，所以迟到了。", "他努力，所以成功了。"],
        "condition": ["如果明天下雨，我们就不去。", "只要努力，就会进步。", "假如你来，我就去接你。", "只有坚持，才能成功。", "如果时间允许，我会参加。"],
        "contrast": ["天气很好，但是风很大。", "他很累，可是还在坚持。", "她很忙，然而还是来了。", "这个办法不错，不过有点慢。", "他想去，可是没时间。"],
        "concession": ["虽然很累，他还是完成了。", "尽管下雨，比赛照常进行。", "即使困难，我们也不放弃。", "虽然年纪小，但很懂事。", "尽管很远，她还是去了。"],
        "sequence": ["首先洗手，然后吃饭。", "首先拟计划，接着执行，最后总结。", "先做作业，然后去玩。", "首先阅读，最后回答问题。", "先把材料准备好，然后开始。"],
    }
    rows = []
    for i in range(100):
        kind = list(templates)[i % 5]
        rows.append((templates[kind][(i // 5) % len(templates[kind])], kind))
    ok = sum(discourse_type(t) == k for t, k in rows)
    print(f"zh discourse frozen100: {ok}/100")


if __name__ == "__main__":
    main()
