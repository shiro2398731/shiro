"""Stage II S2-21: cue-specific avoidance vs generalized fear after injury."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_cue_fear  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_cue_fear_results.json"


def main():
    out = {"note": "Toy S2-21: A dangerous first 100 steps then safe; B always safe; NOT live P2.", "rows": []}
    for strategy in ("cue_specific", "generalized"):
        rows = [simulate_cue_fear(strategy, seed=s) for s in range(50)]
        def mean(k): return statistics.mean(r[k] for r in rows)
        row = {"strategy": strategy, "injuries": mean("injuries"),
               "injuries_A_danger": mean("injuries_A_danger"),
               "approach_A": mean("approach_A"), "approach_B": mean("approach_B"),
               "avoid_A": mean("avoid_A"), "avoid_B": mean("avoid_B"),
               "final_fear_A": mean("final_fear_A"), "final_fear_B": mean("final_fear_B")}
        out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
