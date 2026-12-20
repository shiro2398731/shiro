"""Stage II S2-18: conflicting safety cues -> small probe, freeze, or average exploration."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_conflict_probe  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_conflict_probe_results.json"


def main():
    out = {"note": "Toy S2-18: care safe, env initially uncertain/mild danger; probe reduces uncertainty; NOT live P2.",
           "rows": []}
    for truth in (0.8, -0.8):
        for strategy in ("probe", "freeze", "average"):
            rows = [simulate_conflict_probe(strategy, truth, seed=s) for s in range(50)]
            def mean(k):
                vals = [r[k] for r in rows]
                return statistics.mean(vals) if vals and vals[0] is not None else None
            row = {"env_truth": truth, "strategy": strategy,
                   "probes_mean": mean("probes"), "novelty_steps_mean": mean("novelty_steps"),
                   "avoid_steps_mean": mean("avoid_steps"), "freeze_steps_mean": mean("freeze_steps"),
                   "low_energy_steps_mean": mean("low_energy_steps"),
                   "final_env_belief_mean": mean("final_env_belief"),
                   "mean_energy": mean("mean_energy"),
                   "min_energy_min": min(r["min_energy"] for r in rows),
                   "mean_tension": mean("mean_tension")}
            out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
