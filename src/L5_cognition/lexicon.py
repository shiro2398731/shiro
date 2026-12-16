"""Small explicit lexical prior for the non-LLM baseline.

This is a general synonym/particle normalizer, not a semantic parser.
It exists so the baseline can separate lexical variation from structural
understanding; open-domain paraphrase remains unsolved.
"""
from __future__ import annotations

SYNONYMS = [
    ("收拾", "整理", "清理", "打扫"),
    ("桌子", "桌面", "台面"),
    ("拿", "带上", "带", "携带"),
    ("关", "关闭", "关掉"),
    ("开", "打开"),
    ("看", "看见", "看到", "阅读"),
    ("喜欢", "爱", "喜爱"),
    ("买", "购买"),
    ("走", "去", "前往"),
    ("说", "讲"),
    ("想", "思考"),
    ("记住", "记得", "记"),
    ("忘记", "忘"),
    ("雨伞", "伞"),
    ("公园", "园子"),
    ("明天", "明日"),
    ("今天", "今日"),
    ("吃饭", "用餐"),
    ("睡觉", "休息"),
]

PARTICLES = ("一下", "了", "着", "地", "得", "吧", "呀", "呢")


def canonicalize(text: str) -> str:
    value = str(text or "")
    for group in SYNONYMS:
        for alias in sorted(group, key=len, reverse=True):
            if alias in value:
                value = value.replace(alias, group[0])
    for particle in PARTICLES:
        value = value.replace(particle, "")
    return value
