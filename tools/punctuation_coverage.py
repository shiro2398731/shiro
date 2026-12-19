"""Stage G: frozen-100 punctuation-name coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import punctuation_names  # noqa: E402

ITEMS = [("，", "逗号"), ("。", "句号"), ("？", "问号"), ("！", "感叹号"), ("：", "冒号"),
         ("；", "分号"), ("“", "左双引号"), ("”", "右双引号"), ("（", "左括号"), ("）", "右括号"),
         ("《", "左书名号"), ("》", "右书名号"), ("—", "破折号"), ("…", "省略号")]


def main():
    ok = 0
    for i in range(100):
        ch, name = ITEMS[i % len(ITEMS)]
        ok += int(punctuation_names(f"这是测试{ch}文本") == [name])
    print(f"zh punctuation-name frozen100: {ok}/100")


if __name__ == "__main__":
    main()
