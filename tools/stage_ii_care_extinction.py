"""Stage II S2-6: extinction of a previously predictive safety signal."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_care_signal_extinction  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_care_extinction_results.json"


def mean(rows, k):
    return statistics.mean(r[k] for r in rows)


def main():
    out = {"note": "Toy S2-6 extinction; NOT live P2; no words/LLM.", "results": []}
    for n_ext in (0, 5, 20, 60, 120):
        rows = [simulate_care_signal_extinction(1.0, n_ext, seed=s) for s in range(20)]
        row = {"extinct_trials": n_ext,
               "safety_before": mean(rows, "safety_S1_before_extinction"),
               "safety_after": mean(rows, "safety_S1_after_extinction"),
               "novelty_steps": mean(rows, "novelty_steps"),
               "mean_tension": mean(rows, "mean_tension"),
               "final_tension": mean(rows, "final_tension")}
        out["results"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
