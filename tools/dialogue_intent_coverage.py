"""Stage G: frozen-100 dialogue-intent surface rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import dialogue_intent_rule  # noqa: E402

T = {
    "greeting": ["你好呀。", "您好！", "早上好，今天也要加油。", "嗨，最近好吗？", "晚上好。", "哈喽～"],
    "thanks": ["谢谢你帮我。", "非常感谢你的帮助。", "多谢你！", "真的很感激。", "谢谢，辛苦了。"],
    "apology": ["对不起，我迟到了。", "很抱歉给你添麻烦。", "不好意思，借过一下。", "请见谅。", "抱歉，我忘了。"],
    "farewell": ["再见，明天见。", "拜拜！", "回头见。", "告辞了。", "再见了，朋友。"],
    "request": ["请帮我拿一下书。", "你能帮我看看吗？", "可以帮我开窗吗？", "麻烦你关上门。", "请安静一点。"],
}


def main():
    rows = []
    for i in range(100):
        k = list(T)[i % 5]
        rows.append((T[k][(i // 5) % len(T[k])], k))
    ok = sum(dialogue_intent_rule(t) == k for t, k in rows)
    print(f"zh dialogue-intent frozen100: {ok}/100")


if __name__ == "__main__":
    main()
