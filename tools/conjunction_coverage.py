"""Stage G: frozen-100 conjunction/connectivity-word category coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import conjunction_groups  # noqa: E402

T = {
    "coordinate": ["我和你一起去。", "书与笔都在桌上。", "苹果以及香蕉。", "他并且同意。"],
    "alternative": ["喝茶或者咖啡。", "你去还是我去？", "要么走要么留。", "今天或明天。"],
    "contrast": ["天气冷，但是阳光好。", "很累，可是还要做。", "他很忙，然而仍然来了。", "不错，不过太贵。"],
    "causal": ["因为下雨，所以没去。", "生病了，因此请假。", "由于堵车迟到了。", "他努力，所以成功。"],
    "conditional": ["如果下雨就不去。", "只要你来就行。", "只有坚持才成功。", "假如有时间就去。"],
    "additive": ["不但好看，而且便宜。", "不仅聪明，而且努力。", "甚至没吃饭。"],
}


def main():
    ok = 0
    for i in range(100):
        k = list(T)[i % 6]
        if conjunction_groups(T[k][(i // 6) % len(T[k])]) == [k]:
            ok += 1
    print(f"zh conjunction-category frozen100: {ok}/100")


if __name__ == "__main__":
    main()

