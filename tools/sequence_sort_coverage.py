"""Stage G: frozen-100 explicit sequence-marker sentence sorting coverage."""
from __future__ import annotations

import itertools
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import sort_by_sequence  # noqa: E402

S = [["首先洗手。", "然后吃饭。", "最后洗碗。"], ["首先拟计划。", "接着执行。", "最后总结。"],
     ["首先阅读题干。", "然后看材料。", "最后作答。"]]


def main():
    ok = 0
    perms = list(itertools.permutations([0, 1, 2]))
    for i in range(100):
        base = S[i % len(S)]
        p = perms[i % len(perms)]
        shuffled = [base[j] for j in p]
        ok += int(sort_by_sequence(shuffled) == base)
    print(f"zh sequence-sort frozen100: {ok}/100")


if __name__ == "__main__":
    main()
