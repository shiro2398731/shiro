"""Fresh 100-seed validation of graded care across initial fear (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import graded_care_fear_sweep  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_graded_care_fear_validation.json"
FEARS = (0.10, 0.30, 0.50, 0.70, 0.90)
LEVELS = (0.0, 0.60, 0.80)


def run_graded_care_fear_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    g = graded_care_fear_sweep(seeds=seeds, fears=FEARS, care_levels=LEVELS)
    return {"note": "Fresh seeds 1000-1099; isolated constructed grounded-action toy, p_harm=.45, care_mode=graded_probability; no live P2/LLM.",
            "seeds": seeds, "fears": list(FEARS), "care_levels": list(LEVELS),
            "configs": {str(f): {str(ca): d for ca, d in row.items()} for f, row in g.items()}}


def main():
    out = run_graded_care_fear_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for f, row in out["configs"].items():
        for ca, d in row.items():
            print("fear", f, "care", ca, "nov", round(d["mean_novelty"], 3),
                  "harms", round(d["mean_harms"], 2), "highF", round(d["mean_high_fear_steps"], 2),
                  "unmet", round(d["mean_unmet"], 3), "rests", round(d["mean_rests"], 2),
                  "cares", round(d["mean_cares"], 2), "safe", round(d["mean_safe_probes"], 2),
                  "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
