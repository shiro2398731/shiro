"""Fresh 100-seed validation of value-aware mixed safe fallback (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.integrated_safety_exploration_research import safe_value_comparison  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_mix_validation.json"


def run_mix_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    sweep = safe_value_comparison(seeds=seeds)
    return {"note": "Fresh seeds 1000-1099; isolated integrated safety/fatigue toy, p_harm=.45; no live P2/LLM.",
            "seeds": seeds, "safe_values": {str(k): v for k, v in sweep.items()}}


def main():
    out = run_mix_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for sn, row in out["safe_values"].items():
        print("safe_novelty", sn)
        for name, d in row.items():
            print(" ", name, "novelty", round(d["mean_novelty_total"], 3),
                  "highF", round(d["mean_high_fear_steps"], 2), "harms", round(d["mean_harms"], 2),
                  "unmet", round(d["mean_unmet_integral"], 3), "lowE", round(d["mean_low_energy_steps"], 2),
                  "risky", round(d["mean_risky_explores"], 2), "safe", round(d["mean_safe_explores"], 2),
                  "caution", round(d["mean_caution"], 3), "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
