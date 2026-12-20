"""Stage II S2-11: same caregiver, context-specific safety/danger discrimination."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_context_safety  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_context_safety_results.json"


def main():
    out = {"note": "Toy S2-11; same cue A safe in one context, harmful in another; NOT live P2.", "rows": []}
    for sensitive in (False, True):
        rows = [simulate_context_safety(sensitive, seed=s) for s in range(20)]
        def mean(k): return statistics.mean(r[k] for r in rows)
        row = {"context_sensitive": sensitive,
               "learned_A_safe": mean("learned_A_safe"),
               "learned_A_danger": mean("learned_A_danger"),
               "context_gap": mean("context_gap"),
               "safe_approach_rate": mean("safe_approach_rate"),
               "danger_avoid_rate": mean("danger_avoid_rate"),
               "context_discrimination_accuracy": mean("context_discrimination_accuracy")}
        out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
