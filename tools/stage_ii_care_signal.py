"""Stage II S2-5: total caregiving fixed, vary only signal predictability."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_care_signal  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_care_signal_results.json"


def mean(rows, k):
    return statistics.mean(r[k] for r in rows)


def main():
    out = {"note": "Toy S2-5; total care fixed 90/180, only signal predictability varies; NOT live P2 evidence.",
           "results": []}
    for p in (0.0, 0.5, 1.0):
        rows = [simulate_care_signal(p, seed=s) for s in range(20)]
        row = {"predictability": p,
               "total_care_mean": mean(rows, "total_care"),
               "care_S1_mean": mean(rows, "care_given_S1"),
               "care_S0_mean": mean(rows, "care_given_S0"),
               "learned_safety_S1": mean(rows, "learned_safety_S1"),
               "learned_safety_S0": mean(rows, "learned_safety_S0"),
               "safety_gap": mean(rows, "safety_gap"),
               "novelty_steps": mean(rows, "novelty_steps"),
               "approach_s1_steps": mean(rows, "approach_s1_steps"),
               "mean_tension": mean(rows, "mean_tension")}
        out["results"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
