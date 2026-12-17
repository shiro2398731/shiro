"""Held-out NL understanding baseline (not used to tune the lexicon)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.framework.dialogue import DialogueMemory  # noqa: E402

PARAPHRASE = [
    ("收拾房间", "整理屋子"),
    ("擦一下桌子", "抹桌子"),
    ("去公园散步", "逛公园"),
    ("关上窗", "把窗关掉"),
    ("买瓶水", "购买一瓶水"),
    ("带上眼镜", "拿眼镜"),
    ("看会儿书", "阅读书"),
    ("记住这事", "记得这件事"),
]

NEGATION = [
    ("可以出去", "不可以出去"),
    ("已经完成", "尚未完成"),
    ("允许进入", "禁止进入"),
    ("喜欢猫", "不喜欢猫"),
    ("明天去", "明天不去"),
]

COREFERENCE = [
    ("爸爸把杯子端到厨房。他放下它。", "他", "爸爸"),
    ("小猫看见毛线球。它滚到沙发下。", "它", "毛线球"),
    ("姐姐拿起书。她翻开它。", "她", "姐姐"),
]

CORRECTION = [
    ("今天是周五。", "不对，今天是周六。", "周六"),
    ("灯在客厅。", "不是客厅，是卧室。", "卧室"),
    ("他们明天去。", "不对，他们后天去。", "后天"),
]


FOLLOWUP = [
    ("妈妈把饼干放在桌上。", "刚才说的是什么？", "妈妈把饼干放在桌上"),
    ("小灯看见雨伞。", "刚才谁看见什么？", "小灯"),
    ("妈妈把饼干放在桌上。", "妈妈把什么放桌上？", "饼干"),
]


def run() -> dict:
    rel = DialogueMemory._related_text
    same = sum(1 for a, b in PARAPHRASE if rel(a, b))
    neg = sum(1 for a, b in NEGATION if not rel(a, b))
    coref = 0
    for text, pronoun, expected in COREFERENCE:
        mem = DialogueMemory()
        resolved = mem.resolve_reference(text)
        if expected in resolved and pronoun not in resolved:
            coref += 1
    corr = 0
    for statement, correction, expected in CORRECTION:
        mem = DialogueMemory()
        mem.observe_statement(statement)
        if (mem.apply_correction(correction)
                and expected in mem.semantic_memory.get(
                    "last_statement", "")):
            corr += 1
    followup_ok = 0
    for statement, question, expected in FOLLOWUP:
        mem = DialogueMemory()
        mem.observe_statement(statement)
        mem.resolve_reference(statement)
        answer = mem.answer_followup(question)
        if expected in answer:
            followup_ok += 1
    total = (len(PARAPHRASE) + len(NEGATION)
             + len(COREFERENCE) + len(CORRECTION) + len(FOLLOWUP))
    return {
        "llm_used": False,
        "total": total,
        "pass": same + neg + coref + corr + followup_ok,
        "paraphrase": [same, len(PARAPHRASE)],
        "negation": [neg, len(NEGATION)],
        "coreference": [coref, len(COREFERENCE)],
        "correction": [corr, len(CORRECTION)],
        "followup": [followup_ok, len(FOLLOWUP)],
    }


def main() -> int:
    r = run()
    print(f"held-out: {r['pass']}/{r['total']}")
    for key in ("paraphrase", "negation", "coreference",
                "correction", "followup"):
        a, b = r[key]
        print(f"{key}: {a}/{b}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
