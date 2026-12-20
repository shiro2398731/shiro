"""Candidate-only source-level guard for memory/recall-only goal loops (S2-74).

NOT wired into process_2_mind / DialogueMemory; no LLM. Pure policy helpers
for future review/tests: if the recent goal-source window has zero external/
self/concern sources and only memory/recall, do not start another memory goal;
prefer rest/quiet/wait for real input. Return reasons for logging.
"""
from __future__ import annotations


def goal_source_counts(goal_sources_window) -> dict:
    w = dict(goal_sources_window or {})
    keys = ("input", "concern", "self", "memory", "recall", "unknown")
    return {k: int(w.get(k, 0) or 0) for k in keys}


def is_memory_goal_closed_loop(goal_sources_window) -> bool:
    """True if recent goal sources are exclusively memory/recall-like with no
    input/concern/self source. If other non-memory sources exist, returns False."""
    c = goal_source_counts(goal_sources_window)
    non_memory = c["input"] + c["concern"] + c["self"]
    mem = c["memory"] + c["recall"]
    return non_memory <= 0 and mem > 0


def memory_goal_decision(goal_sources_window, active_goal_source: str = "",
                         active_goal_attempts: int = 0,
                         max_memory_goal_attempts: int = 1) -> dict:
    """Candidate decision for starting/continuing a memory-sourced goal.
    Returns allow_memory_goal bool + action suggestion + reason. Pure helper;
    does not change any state. Conservative: memory-only source window or a
    memory-sourced goal that already failed/attempted >= max -> cooldown/quiet."""
    c = goal_source_counts(goal_sources_window)
    closed = is_memory_goal_closed_loop(goal_sources_window)
    if closed:
        return {"allow_memory_goal": False, "suggested_action": "quiet_or_rest",
                "reason": "memory_recall_only_no_external_self_concern", "counts": c,
                "closed_loop": True}
    if active_goal_source == "memory" and int(active_goal_attempts) >= int(max_memory_goal_attempts):
        return {"allow_memory_goal": False, "suggested_action": "settle_memory_goal_and_rest",
                "reason": "memory_goal_attempt_limit_reached", "counts": c,
                "closed_loop": False}
    return {"allow_memory_goal": True, "suggested_action": "normal_goal_selection",
            "reason": "has_external_or_self_source", "counts": c, "closed_loop": False}
