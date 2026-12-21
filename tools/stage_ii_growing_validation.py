"""Fresh 100-seed validation of growing time-since-harm caution decay (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.integrated_safety_exploration_research import growing_caution_comparison  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_growing_caution_validation.json"


def run_growing_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    cases = growing_caution_comparison(seeds=seeds)
    return {"note": "Fresh seeds 1000-1099; isolated integrated safety/fatigue toy; no live P2/LLM.",
            "seeds": seeds, "cases": cases}


def main():
    out = run_growing_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for case, row in out["cases"].items():
        print(case)
        for name in ("integrated", "adaptive_gate", "recover_003", "growing_A", "growing_B"):
            d = row[name]
            print(" ", name, "novelty", round(d["mean_novelty_total"], 3),
                  "highF", round(d["mean_high_fear_steps"], 2),
                  "harms", round(d["mean_harms"], 2),
                  "unmet", round(d["mean_unmet_integral"], 3),
                  "caution", round(d["mean_caution"], 3),
                  "lateNov", round(d["mean_late_novelty_total"], 3),
                  "lateHarms", round(d["mean_late_harms"], 2),
                  "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
