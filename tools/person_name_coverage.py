"""Stage G: frozen-100 rule-based person-name extraction coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import extract_person_names  # noqa: E402

NAMES = ["张三", "李四", "王小明", "赵丽", "陈小华", "林静"]
T = ["他叫{name}。", "她名叫{name}。", "我的姓名是{name}。", "我是{name}。", "他是{name}。", "她是{name}。"]


def main():
    ok = 0
    for i in range(100):
        n = NAMES[i % len(NAMES)]
        text = T[i % len(T)].format(name=n)
        ok += int(extract_person_names(text) == [n])
    print(f"zh person-name extraction frozen100: {ok}/100")


if __name__ == "__main__":
    main()
