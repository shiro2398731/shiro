"""Stage G: frozen-100 ba/bei role extraction rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import ba_bei_roles  # noqa: E402

AGENTS = ["小明", "小红", "老师", "妈妈", "爸爸"]
OBJECTS = ["书", "杯子", "钥匙", "衣服", "苹果"]
PLACES = ["桌上", "包里", "盒子里", "椅子上", "书架上"]


def main():
    ok = 0
    for i in range(100):
        a, o, p = AGENTS[i % 5], OBJECTS[(i // 5) % 5], PLACES[(i // 25) % 5]
        if i % 2:
            text = f"{a}把{o}放在{p}"
        else:
            text = f"{o}被{a}放在{p}"
        r = ba_bei_roles(text)
        ok += int(r == {"agent": a, "patient": o, "location": p})
    print(f"zh ba-bei roles frozen100: {ok}/100")


if __name__ == "__main__":
    main()
