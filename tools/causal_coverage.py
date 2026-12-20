"""Stage G: frozen-100 causal template extraction coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import extract_causal  # noqa: E402

CAUSES = ["下雨", "生病", "堵车", "停电", "睡着了"]
EFFECTS = ["没出门", "请假了", "迟到了", "停电了", "没吃饭"]


def main():
    ok = 0
    for i in range(100):
        c, e = CAUSES[i % 5], EFFECTS[(i // 5) % 5]
        if i % 2:
            text = f"因为{c}，所以{e}。"
        else:
            text = f"由于{c}，导致{e}。"
        ok += int(extract_causal(text) == [{"cause": c, "effect": e}])
    print(f"zh causal-template frozen100: {ok}/100")


if __name__ == "__main__":
    main()
