"""Stage G: frozen-100 evidential/source marker surface coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import evidential_marker  # noqa: E402

T = {
    "hearsay": ["听说他明天要来。", "据说这里很漂亮。", "据报道发生了火灾。", "有人说会上涨。", "据称他辞职了。"],
    "opinion": ["我认为这个办法可行。", "我觉得很好吃。", "在我看来这不是问题。", "个人认为应该先等等。", "依我看应该同意。"],
    "none": ["今天天气很好。", "他去学校了。", "我喜欢苹果。", "我们明天见。", "这朵花很红。"],
}


def main():
    ok = 0
    for i in range(100):
        k = list(T)[i % 3]
        ok += int(evidential_marker(T[k][(i // 3) % len(T[k])]) == (None if k == "none" else k))
    print(f"zh evidential-marker frozen100: {ok}/100")


if __name__ == "__main__":
    main()
