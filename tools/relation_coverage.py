"""Stage G: frozen-100 rule-based relation-triple extraction coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import extract_relations  # noqa: E402

NAMES = ["小明", "小红", "王老师", "李四", "张阿姨"]
RELS = ["父亲", "母亲", "老师", "学生", "朋友", "丈夫", "妻子", "哥哥", "姐姐"]


def main():
    ok = 0
    for i in range(100):
        a = NAMES[i % len(NAMES)]; b = NAMES[(i // 5) % len(NAMES)]; r = RELS[i % len(RELS)]
        text = f"{a}是{b}的{r}。"
        got = extract_relations(text)
        ok += int(got == [{"subject": a, "object": b, "relation": r}])
    print(f"zh relation-extraction frozen100: {ok}/100")


if __name__ == "__main__":
    main()
