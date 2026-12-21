"""Fresh 100-seed validation of pure curiosity-triggered safe probing (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.integrated_safety_exploration_research import pure_curiosity_probe_sweep  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_curiosity_validation.json"
THS = (0.40, 0.45, 0.50, 0.55, 0.60, 0.75)


def run_curiosity_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    sw = pure_curiosity_probe_sweep(seeds=seeds, thresholds=THS)
    return {"note": "Fresh seeds 1000-1099; isolated integrated safety/fatigue toy, safe_novelty=.02 p_harm=.45; no live P2/LLM.",
            "seeds": seeds, "recover": sw["recover"], "mix_period3": sw["mix_period3"],
            "thresholds": {str(k): v for k, v in sw["thresholds"].items()}}


def main():
    out = run_curiosity_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for name in ("recover", "mix_period3"):
        d = out[name]
        print(name, "nov", round(d["mean_novelty_total"], 3), "highF", round(d["mean_high_fear_steps"], 2),
              "harms", round(d["mean_harms"], 2), "unmet", round(d["mean_unmet_integral"], 3),
              "lowE", round(d["mean_low_energy_steps"], 2), "risky", round(d["mean_risky_explores"], 2),
              "safe", round(d["mean_safe_explores"], 2))
    for ct, d in out["thresholds"].items():
        print("pure ct", ct, "nov", round(d["mean_novelty_total"], 3), "highF", round(d["mean_high_fear_steps"], 2),
              "harms", round(d["mean_harms"], 2), "unmet", round(d["mean_unmet_integral"], 3),
              "lowE", round(d["mean_low_energy_steps"], 2), "risky", round(d["mean_risky_explores"], 2),
              "safe", round(d["mean_safe_explores"], 2), "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
