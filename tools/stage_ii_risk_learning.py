"""Stage II S2-20: risk learning when a dangerous environment becomes safe."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_risk_learning  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_risk_learning_results.json"


def main():
    out = {"note": "Toy S2-20: env dangerous(-.8,injury .6) for 80 steps then safe(+.8,0 injury); NOT live P2.",
           "rows": []}
    for strategy in ("naive", "risk_aware_stop", "risk_learner"):
        rows = [simulate_risk_learning(strategy, seed=s) for s in range(50)]
        def mean(k): return statistics.mean(r[k] for r in rows)
        row = {"strategy": strategy, "probes_mean": mean("probes"),
               "injuries_mean": mean("injuries"),
               "injuries_danger_mean": mean("injuries_danger"),
               "injuries_safe_mean": mean("injuries_safe"),
               "novelty_steps_mean": mean("novelty_steps"),
               "rest_steps_mean": mean("rest_steps"),
               "final_env_belief_mean": mean("final_env_belief"),
               "final_risk_belief_mean": mean("final_risk_belief"),
               "min_energy_min": min(r["min_energy"] for r in rows),
               "mean_energy_danger": mean("mean_energy_danger"),
               "mean_energy_safe": mean("mean_energy_safe")}
        out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
