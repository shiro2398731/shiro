"""Fresh 100-seed validation: harm-driven adaptive caution gate vs fixed triple gate."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.integrated_safety_exploration_research import simulate_safety_exploration  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_caution_validation.json"


def run_caution_validation(seeds=range(1000, 1100), steps=400) -> dict:
    seeds = list(seeds)
    out = {"note": "Fresh seeds 1000-1099; isolated integrated safety/fatigue toy; no live P2/LLM.",
           "seeds": seeds, "regimes": {}}
    for ph in (0.20, 0.45, 0.70):
        row = {}
        for p in ("integrated", "adaptive_gate"):
            runs = [simulate_safety_exploration(p, seed=s, steps=steps, p_harm=ph) for s in seeds]
            row[p] = {
                "mean_low_energy_steps": statistics.fmean(r.low_energy_steps for r in runs),
                "total_crashes": sum(r.crashes for r in runs),
                "mean_high_fear_steps": statistics.fmean(r.high_fear_steps for r in runs),
                "mean_harms": statistics.fmean(r.harms for r in runs),
                "mean_novelty_total": statistics.fmean(r.novelty_total for r in runs),
                "mean_unmet_integral": statistics.fmean(r.unmet_integral for r in runs),
                "mean_risky_explores": statistics.fmean(r.risky_explores for r in runs),
                "mean_safe_explores": statistics.fmean(r.safe_explores for r in runs),
            }
        out["regimes"][str(ph)] = row
    return out


def main():
    out = run_caution_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for ph, row in out["regimes"].items():
        print("p_harm", ph)
        for p, d in row.items():
            print(" ", p, {k: round(v, 3) if isinstance(v, float) else v for k, v in d.items()})


if __name__ == "__main__":
    main()
