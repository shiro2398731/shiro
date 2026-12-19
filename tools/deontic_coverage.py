"""Stage G: frozen-100 deontic/advice marker surface coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import deontic_marker  # noqa: E402

T = {
    "obligation": ["你必须按时完成。", "我们应该互相帮助。", "学生应当认真学习。", "这个事情需要处理。", "你必须先洗手。"],
    "prohibition": ["请不要说话。", "这里禁止吸烟。", "不得随地吐痰。", "不准迟到。", "别走！"],
    "advice": ["我建议你先休息。", "你最好早点去。", "可以试试这个办法。", "建议多喝水。", "最好提前预约。"],
}


def main():
    ok = 0
    for i in range(100):
        k = list(T)[i % 3]
        ok += int(deontic_marker(T[k][(i // 3) % len(T[k])]) == k)
    print(f"zh deontic-marker frozen100: {ok}/100")


if __name__ == "__main__":
    main()
