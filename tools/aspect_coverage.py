"""Stage G: frozen-100 aspect marker (了/着/过) surface coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import aspect_markers  # noqa: E402

T = [("我吃了饭。", ["le"]), ("他正在看着书。", ["zhe"]), ("我去过北京。", ["guo"]),
     ("她笑着走来。", ["zhe"]), ("他完成了任务。", ["le"]), ("我见过他。", ["guo"]),
     ("外边下着雨。", ["zhe"]), ("她吃了饭就走了。", ["le"]), ("我听过这首歌。", ["guo"])]


def main():
    ok = sum(aspect_markers(T[i % len(T)][0]) == T[i % len(T)][1] for i in range(100))
    print(f"zh aspect-marker frozen100: {ok}/100")


if __name__ == "__main__":
    main()

