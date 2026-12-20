"""Stage II S2-19: risky probing — naive keeps probing, risk-aware stops after injury/bad evidence."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_risky_probe  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_risky_probe_results.json"


def main():
    out = {"note": "Toy S2-19: probing can cause injury; NOT live P2; no words/LLM.", "rows": []}
    for truth in (0.8, -0.8):
        for p_inj in (0.0, 0.3, 0.6):
            for strategy in ("risk_aware", "naive", "freeze"):
                rows = [simulate_risky_probe(strategy, truth, p_inj, seed=s) for s in range(50)]
                def mean(k): return statistics.mean(r[k] for r in rows)
                row = {"env_truth": truth, "injury_prob": p_inj, "strategy": strategy,
                       "probes_mean": mean("probes"), "injuries_mean": mean("injuries"),
                       "novelty_steps_mean": mean("novelty_steps"),
                       "avoid_steps_mean": mean("avoid_steps"),
                       "freeze_steps_mean": mean("freeze_steps"),
                       "min_energy_min": min(r["min_energy"] for r in rows),
                       "mean_energy": mean("mean_energy"),
                       "mean_tension": mean("mean_tension"),
                       "final_env_belief_mean": mean("final_env_belief")}
                out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
