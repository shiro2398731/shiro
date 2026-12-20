"""Stage II S2-50: initial probe interval x backoff ratio robustness grid (cap 80 fixed)."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_adaptive_probe_trust as sim  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_probe_timing_grid_results.json"


def main():
    out = {"note": "Toy S2-50: initial_interval 10/20/40 x backoff 1.5/2/3; cap80; heal/worsen x mean20/80; 20 seeds; NOT live P2.",
           "rows": []}
    seeds = 20
    for init in (10, 20, 40):
        for backoff in (1.5, 2.0, 3.0):
            heal_all = []; bad_all = []
            for mean in (20, 80):
                heal_all += [sim(mean, mode="heal", initial_interval=init, max_interval=80,
                                 backoff=backoff, trust_gain=0.25, trust_loss_mult=0.5, seed=s)
                             for s in range(seeds)]
                bad_all += [sim(mean, mode="worsen", initial_interval=init, max_interval=80,
                                backoff=backoff, trust_gain=0.25, trust_loss_mult=0.5, seed=s)
                            for s in range(seeds)]
            cleared = [r for r in heal_all if r["cleared"]]
            row = {"initial_interval": init, "backoff": backoff, "max_interval": 80,
                   "heal_cleared_rate": len(cleared) / len(heal_all),
                   "heal_mean_trials_to_clear": statistics.mean(r["trials_to_clear"] for r in cleared) if cleared else None,
                   "heal_mean_total_injuries": statistics.mean(r["injuries"] for r in heal_all),
                   "worsen_mean_total_injuries": statistics.mean(r["injuries"] for r in bad_all),
                   "worsen_mean_clearances": statistics.mean(r["clearances"] for r in bad_all),
                   "worsen_mean_final_trust": statistics.mean(r["final_trust"] for r in bad_all),
                   "worsen_mean_final_interval": statistics.mean(r["final_interval"] for r in bad_all)}
            out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
