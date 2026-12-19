"""Stage G: frozen-100 modal-particle lexicon coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import modal_particles  # noqa: E402

S = [("你去吗？", ["吗"]), ("这是什么呢？", ["呢"]), ("我们走吧！", ["吧"]), ("好啊！", ["啊"]),
     ("真的嘛？", ["嘛"]), ("好哦！", ["哦"]), ("来了啦！", ["啦"]), ("看呐！", ["呐"]),
     ("你好呀！", ["呀"])]


def main():
    ok = sum(modal_particles(t) == exp for _, _ in [(0, 0)] for t, exp in S)
    # frozen 100: cycle the templates
    ok = sum(modal_particles(S[i % len(S)][0]) == S[i % len(S)][1] for i in range(100))
    print(f"zh modal-particle frozen100: {ok}/100")


if __name__ == "__main__":
    main()
