"""Second held-out split: new words/actions, not used to tune mechanisms."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.framework.dialogue import DialogueMemory  # noqa: E402

PARAPHRASE = [
    ("拾掇房间", "整理屋子"),
    ("擦一擦窗", "抹窗"),
    ("逛商场", "去商场"),
    ("把门合上", "关门"),
    ("看这本小说", "阅读小说"),
    ("带上围巾", "拿围巾"),
]

NEGATION = [
    ("可以进入", "不可以进入"),
    ("尚未开始", "已经开始"),
    ("允许进入", "禁止进入"),
]

COREFERENCE = [
    ("哥哥把箱子搬到门口。他放下它。", "他", "哥哥"),
    ("妹妹拿起画笔。她打开它。", "她", "妹妹"),
    ("老师把书递给学生。她拿起它。", "她", "老师"),
]

CORRECTION = [
    ("他说周三来。", "不是周三，是周四。", "周四"),
    ("会议在上午。", "不对，会议在下午。", "下午"),
]

FOLLOWUP = [
    ("哥哥把箱子搬到门口。", "刚才谁搬了箱子？", "哥哥"),
    ("妹妹拿起画笔。", "妹妹拿起了什么？", "画笔"),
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
    follow = 0
    for statement, question, expected in FOLLOWUP:
        mem = DialogueMemory()
        mem.observe_statement(statement)
        mem.resolve_reference(statement)
        if expected in mem.answer_followup(question):
            follow += 1
    total = (len(PARAPHRASE) + len(NEGATION) + len(COREFERENCE)
             + len(CORRECTION) + len(FOLLOWUP))
    return {
        "llm_used": False, "total": total,
        "pass": same + neg + coref + corr + follow,
        "paraphrase": [same, len(PARAPHRASE)],
        "negation": [neg, len(NEGATION)],
        "coreference": [coref, len(COREFERENCE)],
        "correction": [corr, len(CORRECTION)],
        "followup": [follow, len(FOLLOWUP)],
    }


def main() -> int:
    r = run()
    print(f"held-out2: {r['pass']}/{r['total']}")
    for key in ("paraphrase", "negation", "coreference",
                "correction", "followup"):
        a, b = r[key]
        print(f"{key}: {a}/{b}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
