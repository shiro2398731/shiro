"""Non-LLM natural-language understanding baseline.

This is an evaluation harness, not a runtime module. It calls the same
DialogueMemory relation primitive used by goals/projects; no LLM is used.
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.framework.dialogue import DialogueMemory  # noqa: E402

SAME = [
    ("收拾桌面", "整理桌子"),
    ("把灯关掉", "关灯"),
    ("拿一下雨伞", "带上雨伞"),
    ("明天去公园", "明天逛公园"),
    ("记住这个约定", "记住约定"),
]

DIFFERENT = [
    ("今天出门", "今天不出门"),
    ("喜欢猫", "不喜欢猫"),
    ("要出门", "不要出门"),
    ("喝水", "别喝水"),
    ("明天去", "明天不去"),
]

CORE_FERENCE = [
    ("妈妈把饼干放桌上。她拿走了它。", "她", "妈妈"),
    ("小灯看见雨伞。它靠在门边。", "它", "雨伞"),
]

CORRECTION = [
    ("今天是周三。", "不是周三，是周四。", "周四"),
    ("我住在二楼。", "不对，我住三楼。", "三楼"),
]


def run() -> dict:
    rel = DialogueMemory._related_text
    same_ok = sum(1 for a, b in SAME if rel(a, b))
    diff_ok = sum(1 for a, b in DIFFERENT if not rel(a, b))
    correction_ok = 0
    for statement, correction, expected in CORRECTION:
        mem = DialogueMemory()
        mem.observe_statement(statement)
        if (mem.apply_correction(correction)
                and expected in mem.semantic_memory.get(
                    "last_statement", "")):
            correction_ok += 1
    coreference_ok = 0
    for statement, pronoun, expected in CORE_FERENCE:
        mem = DialogueMemory()
        resolved = mem.resolve_reference(statement)
        if expected in resolved and pronoun not in resolved:
            coreference_ok += 1
    result = {
        "llm_used": False,
        "same_total": len(SAME),
        "same_pass": same_ok,
        "different_total": len(DIFFERENT),
        "different_pass": diff_ok,
        "coreference_total": len(CORE_FERENCE),
        "coreference_pass": coreference_ok,
        "correction_total": len(CORRECTION),
        "correction_pass": correction_ok,
        "total": len(SAME) + len(DIFFERENT)
        + len(CORE_FERENCE) + len(CORRECTION),
        "pass": same_ok + diff_ok + coreference_ok + correction_ok,
        "note": "role-slot coreference baseline; no semantic parser",
    }
    return result


def main() -> int:
    r = run()
    print(f"non-LLM baseline: {r['pass']}/{r['total']}")
    print(f"paraphrase: {r['same_pass']}/{r['same_total']}")
    print(f"negation: {r['different_pass']}/{r['different_total']}")
    print(f"coreference: {r['coreference_pass']}/{r['coreference_total']}")
    print(f"correction: {r['correction_pass']}/{r['correction_total']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
