"""Stage II S2-78: read-only dry-run of candidate source-level memory-goal policy on live status snapshot."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.goal_source_policy_research import (  # noqa: E402
    goal_source_counts, is_memory_goal_closed_loop, memory_goal_decision,
)

OUT = ROOT / "data/experiments/stage_ii_source_policy_dryrun.json"


def main():
    s = json.loads((ROOT / "data/state/dialogue_status.json").read_text(encoding="utf-8"))
    w = s.get("goal_sources_window", {})
    active = s.get("active_goal", {}) or {}
    dec = memory_goal_decision(w, active_goal_source=str(s.get("active_goal_source", "")),
                               active_goal_attempts=int(s.get("active_goal_attempts", 0) or 0))
    out = {"note": "Read-only dry-run of candidate source policy against live status snapshot; does not select/start/settle any goal or modify state; no LLM.",
           "live": {"active_goal_text": s.get("active_goal_text"), "active_goal_source": s.get("active_goal_source"),
                    "active_goal_attempts": s.get("active_goal_attempts"), "goal_total": s.get("goal_total"),
                    "goal_idle_s": s.get("goal_idle_s"), "goal_sources_window": goal_source_counts(w),
                    "recalls": s.get("recalls"), "archive_recalls": s.get("archive_recalls"),
                    "memory_reinforcements": s.get("memory_reinforcements"), "evicted": s.get("evicted"),
                    "last_output": str(s.get("last_output", ""))[:100], "last_heard": str(s.get("last_heard", ""))[:100],
                    "last_goal": s.get("last_goal", {}), "goal_selection": s.get("goal_selection", {})},
           "candidate_decision": dec,
           "closed_loop": is_memory_goal_closed_loop(w)}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
