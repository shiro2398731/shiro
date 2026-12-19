"""Stage G: frozen-100 sentence-type (surface punctuation/marker) coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import sentence_type  # noqa: E402


def main():
    templates = {
        "statement": ["今天天气很好。", "他去学校了。", "我们明天见面。", "她喜欢读书。", "这是他的书。"],
        "question": ["你今天去吗？", "他在哪里呢", "这是你的吗", "你吃饭了吗？", "什么时候出发？"],
        "exclamation": ["多么美丽啊！", "太棒了！", "真美！", "好极了！", "这里的风景真好啊！"],
        "imperative": ["请坐下。", "别走！", "不要说话。", "请安静。", "千万别迟到！"],
    }
    rows = []
    for i in range(100):
        kind = list(templates)[i % 4]
        rows.append((templates[kind][(i // 4) % len(templates[kind])], kind))
    ok = sum(sentence_type(t) == k for t, k in rows)
    print(f"zh sentence-type frozen100: {ok}/100")


if __name__ == "__main__":
    main()
