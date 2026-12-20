"""Stage II S2-15: stochastic A/B outcomes and tunable growth threshold."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_stochastic_homeostasis  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_stochastic_sandbox_results.json"


def main():
    out = {"note": "Toy S2-15: stochastic A/B outcomes; tunable growth threshold; NOT live P2; no words/LLM.",
           "thresholds": []}
    for th in (0.2, 0.3, 0.4, 0.5, 0.6):
        rows = [simulate_stochastic_homeostasis(th, seed=s) for s in range(50)]
        def mean(k): return statistics.mean(r[k] for r in rows)
        row = {"growth_threshold": th,
               "novelty_steps_mean": mean("novelty_steps"),
               "novelty_fraction_mean": mean("novelty_fraction"),
               "low_energy_steps_mean": mean("low_energy_steps"),
               "severe_low_energy_steps_mean": mean("severe_low_energy_steps"),
               "mean_energy": mean("mean_energy"), "min_energy_min": min(r["min_energy"] for r in rows),
               "mean_tension": mean("mean_tension"), "mean_growth": mean("mean_growth")}
        out["thresholds"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
