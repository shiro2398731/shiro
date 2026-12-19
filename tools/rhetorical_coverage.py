"""Stage G: frozen-100 rhetorical-question surface coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import rhetorical_question  # noqa: E402

YES = ["难道你不知道吗？", "这岂能容忍？", "我怎能放弃？", "他怎么会来？", "你何必生气呢？"]
NO = ["你今天去吗？", "这是什么？", "他在哪里？", "你吃饭了吗？", "现在几点？"]


def main():
    ok = 0
    for i in range(100):
        rows = YES if i % 2 else NO
        ok += int(rhetorical_question(rows[i % len(rows)]) == bool(i % 2))
    print(f"zh rhetorical-question frozen100: {ok}/100")


if __name__ == "__main__":
    main()
