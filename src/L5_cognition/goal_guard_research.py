"""Candidate-only goal-text guard for P2 old-memory/archive goal loop (S2-71).

NOT imported by live process_2_mind/DialogueMemory; no LLM. It only classifies
goal seed text as degenerate/ineligible for review; source-level pause
(memory/recall-only goals with no input/self/concern) is a separate policy
proposal in docs, not implemented here.
"""
from __future__ import annotations

import re

from .short_loop_research import is_short_fragment_loop

_LAUGH = {"哈", "呵", "嘿", "嘻", "哇", "啊", "哦", "嗯"}
_META = ("我在把", "我正在", "我把", "我刚", "我放弃", "我想把", "我在做")
_TWO_CYCLE_RE = re.compile(r"(.{2,4}?)\1+")


def goal_text_reasons(text: str) -> dict:
    t = str(text or "").strip()
    reasons = []
    if not (2 <= len(t) <= 18):
        reasons.append("length_out_of_range")
    if len(t) >= 2 and len(set(t)) < 2:
        reasons.append("too_few_unique_chars")
    if any(text.startswith(m) for m in _META):
        reasons.append("meta_statement")
    if any(q in text for q in ("吗", "?", "？", "什么", "怎么", "哪")):
        reasons.append("question_like")
    if is_short_fragment_loop(t):
        reasons.append("short_fragment_loop")
    m = _TWO_CYCLE_RE.fullmatch(t)
    if m:
        unit = m.group(1)
        if len(t) >= 4 and any(ch not in _LAUGH for ch in unit) and len(set(unit)) >= 2:
            reasons.append("two_cycle_unit")
    return {"text": t, "eligible_as_goal_text": len(reasons) == 0,
            "degenerate": any(r in reasons for r in ("short_fragment_loop", "two_cycle_unit", "too_few_unique_chars")),
            "reasons": reasons}


def is_degenerate_goal_text(text: str) -> bool:
    return bool(goal_text_reasons(text)["degenerate"])


def autonomous_output_allowed(text: str) -> dict:
    """Maintenance 2026-12-21: quality floor for spontaneous/memory output.
    Rejects <4 chars or <4 distinct chars, degenerate two-cycle repeats, and
    digit-bearing autonomous fragments. Normal replies are not filtered here.
    Floor raised from 3/3 after observing '长超长聊' (4 chars/3 distinct) leak."""
    t = str(text or "").strip()
    reasons = []
    if len(t) < 4 or len(set(t)) < 4:
        reasons.append("below_4char_4distinct_floor")
    info = goal_text_reasons(t)
    if info.get("degenerate"):
        reasons.extend(info.get("reasons") or ["degenerate"])
    if any(ch.isdigit() for ch in t):
        reasons.append("digit_in_autonomous_output")
    return {"allowed": not reasons, "reasons": sorted(set(reasons))}
