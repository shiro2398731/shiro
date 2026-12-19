"""Stage G: frozen-100 Chinese reduplication-pattern rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import reduplication_type  # noqa: E402

S = {
    "AA": ["看看", "想想", "试试", "说说", "走走"],
    "ABB": ["红彤彤", "绿油油", "白茫茫", "亮晶晶", "静悄悄"],
    "AABB": ["高高兴兴", "干干净净", "老老实实", "清清楚楚", "明明白白"],
    "ABAB": ["讨论讨论", "研究研究", "打扫打扫", "休息休息", "考虑考虑"],
    "AABC": ["欣欣向荣", "井井有条", "念念不忘", "依依不舍", "栩栩如生"],
    "ABCC": ["生机勃勃", "喜气洋洋", "小心翼翼", "大名鼎鼎", "兴致勃勃"],
    "ABAC": ["一心一意", "自由自在", "自言自语", "无边无际", "不慌不忙"],
}


def main():
    rows = []
    for i in range(100):
        k = list(S)[i % 7]
        rows.append((S[k][(i // 7) % len(S[k])], k))
    ok = sum(reduplication_type(w) == k for w, k in rows)
    print(f"zh reduplication frozen100: {ok}/100")


if __name__ == "__main__":
    main()
