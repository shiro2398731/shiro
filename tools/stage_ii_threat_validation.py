"""Fresh 100-seed validation for secure-base threat-frequency boundary (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.secure_base_exploration_research import threat_frequency_sweep  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_threat_frequency_validation.json"


def run_threat_validation(seeds=range(1000, 1100), steps=400) -> dict:
    seeds = list(seeds)
    sweep = threat_frequency_sweep(seeds=seeds)
    return {"note": "Fresh seeds 1000-1099; isolated secure-base toy, p_care=.85; no live P2/LLM.",
            "seeds": seeds, "steps": steps,
            "regimes": {str(k): v for k, v in sweep.items()}}


def main():
    out = run_threat_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for pt, row in out["regimes"].items():
        print("p_threat", pt)
        for p, d in row.items():
            print(" ", p, "lowE", round(d["mean_low_energy_steps"], 2),
                  "highF", round(d["mean_high_fear_steps"], 2),
                  "unmet", round(d["mean_unmet_integral"], 3),
                  "novelty", round(d["mean_novelty_total"], 3),
                  "self", round(d["mean_self_soothes"], 2),
                  "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
