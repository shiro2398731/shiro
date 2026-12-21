"""Fresh 100-seed validation of care-reliability sweep (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import care_reliability_sweep  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_care_reliability_validation.json"


def run_care_reliability_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    s = care_reliability_sweep(seeds=seeds)
    return {"note": "Fresh seeds 1000-1099; isolated grounded-action toy care reliability .8/.9/.95/1.0 for hard/g3/g5 under post-care30+post-harm30; contexts F=.90/F=.70/E=.15 F=.70; no live P2/LLM.",
            "seeds": seeds, "contexts": s}


def main():
    out = run_care_reliability_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for ctx, modes in out["contexts"].items():
        print("\n" + ctx)
        for nm, rows in modes.items():
            for care, d in rows.items():
                print(nm, care, "harms", round(d["mean_harms"], 2),
                      "highF", round(d["mean_high_fear_steps"], 2),
                      round(d["high_fear_median"], 1), round(d["high_fear_p90"], 1), round(d["high_fear_max"], 1),
                      "unmet", round(d["mean_unmet"], 3), "cares", round(d["mean_cares"], 2),
                      "rests", round(d["mean_rests"], 1), "explores", round(d["mean_explores"], 2),
                      "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
