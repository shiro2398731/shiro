"""Stage G: frozen-100 dialogue response-type surface coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import response_type  # noqa: E402

T = {
    "accept": ["好的，没问题。", "可以，我同意。", "行，就这么办。", "当然可以。", "没问题。"],
    "refuse": ["不行，我不同意。", "不可以这样。", "我拒绝。", "不能这么做。", "不同意他的意见。"],
    "uncertain": ["我不知道。", "也许吧。", "不一定。", "可能会吧。", "我不确定。"],
}


def main():
    ok = 0
    for i in range(100):
        k = list(T)[i % 3]
        ok += int(response_type(T[k][(i // 3) % len(T[k])]) == k)
    print(f"zh response-type frozen100: {ok}/100")


if __name__ == "__main__":
    main()
