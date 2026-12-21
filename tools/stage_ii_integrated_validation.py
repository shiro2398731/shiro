"""Fresh 100-seed (1000-1099) validation for integrated safety x fatigue exploration toy."""
from __future__ import annotations

import json
import math
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.integrated_safety_exploration_research import simulate_safety_exploration  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_integrated_validation.json"
POLICIES = ("always_risky", "fatigue_only", "safety_only", "integrated")
DANGERS = (0.20, 0.45, 0.70)


def _stats(vals):
    xs = [float(v) for v in vals]
    m = statistics.fmean(xs); sd = statistics.stdev(xs) if len(xs) > 1 else 0.0
    ci = 1.96 * sd / math.sqrt(len(xs)) if len(xs) > 1 else 0.0
    return {"mean": m, "ci95_low": m - ci, "ci95_high": m + ci}


def run_integrated(seeds=range(1000, 1100), steps: int = 400) -> dict:
    seeds = list(seeds)
    out = {"note": "Fresh seeds 1000-1099; isolated toy only; no live P2/LLM.", "seeds": seeds, "steps": steps, "regimes": {}}
    for ph in DANGERS:
        row = {}
        for p in POLICIES:
            runs = [simulate_safety_exploration(p, seed=s, steps=steps, p_harm=ph) for s in seeds]
            row[p] = {
                "mean_low_energy_steps": _stats([r.low_energy_steps for r in runs]),
                "total_crashes": sum(r.crashes for r in runs),
                "mean_high_fear_steps": _stats([r.high_fear_steps for r in runs]),
                "mean_harms": _stats([r.harms for r in runs]),
                "mean_novelty_total": _stats([r.novelty_total for r in runs]),
                "mean_unmet_integral": _stats([r.unmet_integral for r in runs]),
                "mean_risky_explores": _stats([r.risky_explores for r in runs]),
                "mean_safe_explores": _stats([r.safe_explores for r in runs]),
            }
        out["regimes"][str(ph)] = row
    return out


def main():
    out = run_integrated()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for ph, row in out["regimes"].items():
        print("p_harm", ph)
        for p in POLICIES:
            d = row[p]
            print(" ", p, "lowE", round(d["mean_low_energy_steps"]["mean"], 2),
                  "crash", d["total_crashes"],
                  "highF", round(d["mean_high_fear_steps"]["mean"], 1),
                  "harms", round(d["mean_harms"]["mean"], 1),
                  "novelty", round(d["mean_novelty_total"]["mean"], 2),
                  "unmet", round(d["mean_unmet_integral"]["mean"], 1))


if __name__ == "__main__":
    main()
