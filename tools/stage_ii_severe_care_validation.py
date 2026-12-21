"""Fresh 100-seed validation of severe-only graded care (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import severe_graded_comparison  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_severe_care_validation.json"


def run_severe_care_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    c = severe_graded_comparison(seeds=seeds)
    return {"note": "Fresh seeds 1000-1099; isolated constructed grounded-action toy, p_harm=.45, severe_graded uses fear+caution>=.60 or tension>=.85; no live P2/LLM.",
            "seeds": seeds, "configs": c}


def main():
    out = run_severe_care_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for label, row in out["configs"].items():
        print(label)
        for name, d in row.items():
            print(" ", name, "nov", round(d["mean_novelty"], 3), "harms", round(d["mean_harms"], 2),
                  "highF", round(d["mean_high_fear_steps"], 2), "unmet", round(d["mean_unmet"], 3),
                  "rests", round(d["mean_rests"], 2), "cares", round(d["mean_cares"], 2),
                  "safe", round(d["mean_safe_probes"], 2), "explores", round(d["mean_explores"], 2),
                  "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
