"""Stage II S2-73: read-only dry-run of candidate goal guard on a copy of live dialogue_memory.json."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.framework.dialogue import DialogueMemory  # noqa: E402
from src.L5_cognition.goal_guard_research import goal_text_reasons, is_degenerate_goal_text  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_goal_guard_dryrun.json"


def main():
    live = ROOT / "data/state/dialogue_memory.json"
    d = json.loads(live.read_text(encoding="utf-8"))
    mem = DialogueMemory.from_dict(d)
    rows = mem._goal_source_rows()
    pool_old_valid = []; pool_new_valid = []; blocked_new = []; target_examples = []
    for row in rows:
        raw = str(row.get("text", ""))
        split = " / " in raw
        for text in mem._goal_fragments(raw):
            if split:
                text = mem.goal_phrase(text)
            elif not mem.clean_project_theme(text):
                text = ""
            if not text:
                continue
            reasons = goal_text_reasons(text)
            pool_old_valid.append(text)
            if reasons["eligible_as_goal_text"]:
                pool_new_valid.append(text)
            else:
                blocked_new.append({"text": text[:60], "reasons": reasons["reasons"],
                                    "degenerate": reasons["degenerate"]})
            if text == "长超长超" or "长超" in text:
                target_examples.append({"source_role": row.get("role"), "source_raw_preview": raw[:120],
                                        "fragment": text[:40], "reasons": reasons["reasons"]})
    out = {"note": "Read-only dry-run on copy of live dialogue_memory.json; does NOT write/modify live or select goal; no LLM.",
           "live_memory_copy_turns": len(mem.turns), "anchors": len(mem.anchors),
           "consolidated": len(mem.consolidated), "goal_source_rows": len(rows),
           "old_text_candidates": len(pool_old_valid), "new_eligible": len(pool_new_valid),
           "new_blocked": len(blocked_new),
           "blocked_examples_first20": blocked_new[:20],
           "target_fragment_examples": target_examples[:10],
           "unique_new_eligible_count": len(set(pool_new_valid)),
           "unique_new_eligible_sample": sorted(set(pool_new_valid))[:20]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
