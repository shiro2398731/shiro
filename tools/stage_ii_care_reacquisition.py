"""Stage II S2-7: reacquisition of safety cue after extinction (toy)."""
from __future__ import annotations

import json
import math
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import (  # noqa: E402
    SafetyCueLearner, delta_trials_to_threshold, simulate_care_signal_reacquisition,
)

OUT = ROOT / "data/experiments/stage_ii_care_reacquisition_results.json"


def mean(rows, k):
    return statistics.mean(r[k] for r in rows)


def main():
    # initial learning reference: delta learner from 0 under care every trial
    l0 = SafetyCueLearner(("S1",), alpha=0.05)
    first_reach = None
    for k in range(1, 200):
        l0.observe("S1", 1.0)
        if l0.value["S1"] >= 0.75 and first_reach is None:
            first_reach = k
    l_ext = SafetyCueLearner(("S1",), alpha=0.05)
    for _ in range(180): l_ext.observe("S1", 1.0)
    for _ in range(60): l_ext.observe("S1", 0.0)
    v_ext = l_ext.value["S1"]
    out = {"note": "Toy S2-7 reacquisition; simple delta learner, no extra savings term; NOT live P2.",
           "initial_trials_to_reach_0.75": first_reach,
           "trials_after_extinction_to_reach_0.75": delta_trials_to_threshold(v_ext, 0.75, 0.05),
           "post_extinction_v": v_ext, "reacquisition": []}
    for k in (0, 5, 10, 20, 30, 40):
        rows = [simulate_care_signal_reacquisition(60, k, seed=s) for s in range(20)]
        row = {"reacquire_trials": k,
               "safety_after_extinction": mean(rows, "safety_after_extinction"),
               "safety_after_reacquisition": mean(rows, "safety_after_reacquisition"),
               "novelty_steps": mean(rows, "novelty_steps"),
               "mean_tension": mean(rows, "mean_tension")}
        out["reacquisition"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
