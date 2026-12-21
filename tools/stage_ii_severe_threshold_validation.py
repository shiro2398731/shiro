"""Fresh 100-seed validation of severe care fear-threshold sweep (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import severe_threshold_sweep  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_severe_threshold_validation.json"
THS = (0.60, 0.65, 0.70, 0.75)


def run_severe_threshold_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    sw = severe_threshold_sweep(seeds=seeds, thresholds=THS)
    return {"note": "Fresh seeds 1000-1099; isolated grounded-action toy p_harm=.45 care=.8 severe_graded; varying fear+caution threshold with tension gate .85; no live P2/LLM.",
            "seeds": seeds, "configs": {str(th): row for th, row in sw.items()}}


def main():
    out = run_severe_threshold_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for th, row in out["configs"].items():
        for label, d in row.items():
            print("th", th, label, "nov", round(d["mean_novelty"], 3), "harms", round(d["mean_harms"], 2),
                  "highF", round(d["mean_high_fear_steps"], 2), "unmet", round(d["mean_unmet"], 3),
                  "rests", round(d["mean_rests"], 2), "cares", round(d["mean_cares"], 2),
                  "safe", round(d["mean_safe_probes"], 2), "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
