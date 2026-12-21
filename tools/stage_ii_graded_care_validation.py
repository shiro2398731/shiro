"""Fresh 100-seed validation of graded-probability care access (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import graded_care_comparison  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_graded_care_validation.json"
LEVELS = (0.0, 0.20, 0.40, 0.49, 0.50, 0.60, 0.80, 1.0)


def run_graded_care_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    g = graded_care_comparison(seeds=seeds, care_levels=LEVELS)
    return {"note": "Fresh seeds 1000-1099; isolated constructed grounded-action toy, care_mode=graded_probability, p_harm=.45; no live P2/LLM.",
            "seeds": seeds,
            "default": {str(k): v for k, v in g["default"].items()},
            "initial_fear_070": {str(k): v for k, v in g["initial_fear_070"].items()}}


def main():
    out = run_graded_care_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for label in ("default", "initial_fear_070"):
        print(label)
        for ca, d in out[label].items():
            print(" care", ca, "nov", round(d["mean_novelty"], 3), "harms", round(d["mean_harms"], 2),
                  "highF", round(d["mean_high_fear_steps"], 2), "unmet", round(d["mean_unmet"], 3),
                  "rests", round(d["mean_rests"], 2), "cares", round(d["mean_cares"], 2),
                  "safe", round(d["mean_safe_probes"], 2), "explores", round(d["mean_explores"], 2),
                  "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
