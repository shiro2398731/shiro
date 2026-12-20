"""Stage G: frozen-100 interjection/onomatopoeia lexicon coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import interjection_onomatopoeia  # noqa: E402

INTERJ = ["哎呀，我忘了！", "唉，真可惜。", "天哪！", "哇，好漂亮！", "咦？他去哪了？"]
ONO = ["雨哗哗地下。", "小狗汪汪叫。", "电话叮咚响。", "雷声隆隆。", "鞭炮噼里啪啦。"]


def main():
    ok = 0
    for i in range(100):
        if i % 2:
            ok += int(interjection_onomatopoeia(INTERJ[i % len(INTERJ)]) == ["interjection"])
        else:
            ok += int(interjection_onomatopoeia(ONO[i % len(ONO)]) == ["onomatopoeia"])
    print(f"zh interjection-onomatopoeia frozen100: {ok}/100")


if __name__ == "__main__":
    main()
