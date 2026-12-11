"""Explainable salience for anchoring a turn (not a response filter)."""
from __future__ import annotations

HIGH = (
    "记住", "答应", "承诺", "第一次", "生日", "不要忘", "名字",
    "别忘了", "约定", "以后",
)
MEDIUM = ("喜欢", "陪我", "陪", "爱", "想")


def salience(text: str) -> tuple[int, tuple[str, ...]]:
    text = str(text or "")
    hits = tuple(k for k in HIGH + MEDIUM if k and k in text)
    score = sum(2 if k in HIGH else 1 for k in hits)
    return score, hits
