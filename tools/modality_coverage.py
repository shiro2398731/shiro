"""Stage G: frozen-100 modality/uncertainty marker surface coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import modality_marker  # noqa: E402

HIGH = ["他一定会来。", "这件事肯定是错的。", "结果必然如此。", "绝对不可能。", "毫无疑问。"]
MED = ["他应该会来。", "可能会下雨。", "大概要迟到了。", "也许明天会好。", "或许可以试试。"]
NONE = ["今天天气很好。", "他去学校了。", "我喜欢苹果。", "我们明天见。", "这朵花很红。"]


def main():
    ok = 0
    for i in range(100):
        k = i % 3
        if k == 0:
            ok += int(modality_marker(HIGH[i % len(HIGH)]) == "high")
        elif k == 1:
            ok += int(modality_marker(MED[i % len(MED)]) == "medium")
        else:
            ok += int(modality_marker(NONE[i % len(NONE)]) is None)
    print(f"zh modality-marker frozen100: {ok}/100")


if __name__ == "__main__":
    main()
