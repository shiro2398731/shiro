"""Fresh 100-seed validation: safe-period caution decay recovery (decay .003 vs .01)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.integrated_safety_exploration_research import (  # noqa: E402
    caution_recovery_comparison, summarize_safety_exploration,
)

OUT = ROOT / "data/experiments/stage_ii_caution_recovery_validation.json"


def run_caution_recovery_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    cases = caution_recovery_comparison(seeds=seeds)
    fast = {
        "stable_high": summarize_safety_exploration("adaptive_gate_recover", seeds=seeds,
                                                    p_harm=0.70, p_harm_after=0.70, caution_safe_decay=0.01),
        "high_to_low": summarize_safety_exploration("adaptive_gate_recover", seeds=seeds,
                                                    p_harm=0.70, p_harm_after=0.20, caution_safe_decay=0.01),
    }
    return {"note": "Fresh seeds 1000-1099; isolated integrated safety/fatigue toy; no live P2/LLM.",
            "seeds": seeds, "cases": cases, "fast_decay_01": fast}


def main():
    out = run_caution_recovery_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for case, row in out["cases"].items():
        print(case)
        for name, d in row.items():
            print(" ", name, "novelty", round(d["mean_novelty_total"], 3),
                  "highF", round(d["mean_high_fear_steps"], 2),
                  "harms", round(d["mean_harms"], 2),
                  "unmet", round(d["mean_unmet_integral"], 3),
                  "caution", round(d["mean_caution"], 3),
                  "lateNov", round(d["mean_late_novelty_total"], 3),
                  "lateHighF", round(d["mean_late_high_fear_steps"], 2),
                  "lateHarms", round(d["mean_late_harms"], 2),
                  "crash", d["total_crashes"])
    for k, d in out["fast_decay_01"].items():
        print("fast.01", k, "highF", round(d["mean_high_fear_steps"], 2),
              "caution", round(d["mean_caution"], 3), "unmet", round(d["mean_unmet_integral"], 3))


if __name__ == "__main__":
    main()
