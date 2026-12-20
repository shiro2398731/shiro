"""Stage II S2-17: conflicting safety cues -> hesitate vs average-only."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import (  # noqa: E402
    decide_under_safety_conflict, simulate_conflict_exploration,
)

OUT = ROOT / "data/experiments/stage_ii_safety_conflict_results.json"


def main():
    out = {"note": "Toy S2-17; conflict-aware hesitation vs average-only; NOT live P2; no words/LLM.",
           "decision_table": [], "exploration": []}
    cases = [("both_safe", [1.0, 1.0]), ("both_danger", [-1.0, -1.0]),
             ("conflict_safe_vs_mild_danger", [1.0, -0.4]),
             ("conflict_safe_vs_strong_danger", [1.0, -1.0]),
             ("uncertain_both_zero", [0.0, 0.0]),
             ("mild_safe_small_gap", [0.4, 0.2])]
    for name, vals in cases:
        d = decide_under_safety_conflict(vals)
        out["decision_table"].append({"case": name, "values": vals, "decision": d})
        print(name, vals, "->", d)
    for strat in ("conflict_aware", "average_only"):
        rows = [simulate_conflict_exploration(strat, seed=s) for s in range(50)]
        def mean(k): return statistics.mean(r[k] for r in rows)
        row = {"strategy": strat, "decision": rows[0]["decision"], "mode": rows[0]["mode"],
               "novelty_steps": mean("novelty_steps"),
               "novelty_fraction": mean("novelty_fraction"),
               "hesitation_rate": mean("hesitation_rate"),
               "low_energy_steps": mean("low_energy_steps"),
               "mean_energy": mean("mean_energy"), "min_energy_min": min(r["min_energy"] for r in rows),
               "mean_tension": mean("mean_tension")}
        out["exploration"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
