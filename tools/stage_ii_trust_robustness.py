"""Stage II S2-49: robustness grid for trust/probe/backoff candidate across gain, loss, cap."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_adaptive_probe_trust as sim  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_trust_robustness_results.json"


def main():
    out = {"note": "Toy S2-49 grid: trust_gain, trust_loss_mult, max_interval; heal/worsen; mean20/80; 20 seeds; NOT live P2.",
           "rows": []}
    seeds = 20
    for gain in (0.15, 0.25, 0.35):
        for loss in (0.35, 0.5, 0.65):
            for maxi in (40, 80, 160):
                heal_all = []; bad_all = []
                for mean in (20, 80):
                    h = [sim(mean, mode="heal", initial_interval=20, max_interval=maxi,
                             backoff=2.0, trust_gain=gain, trust_loss_mult=loss, seed=s)
                         for s in range(seeds)]
                    b = [sim(mean, mode="worsen", initial_interval=20, max_interval=maxi,
                             backoff=2.0, trust_gain=gain, trust_loss_mult=loss, seed=s)
                         for s in range(seeds)]
                    heal_all += h; bad_all += b
                cleared = [r for r in heal_all if r["cleared"]]
                row = {"trust_gain": gain, "trust_loss_mult": loss, "max_interval": maxi,
                       "seeds_total": len(heal_all),
                       "heal_cleared_rate": len(cleared) / len(heal_all),
                       "heal_mean_trials_to_clear": statistics.mean(r["trials_to_clear"] for r in cleared) if cleared else None,
                       "heal_mean_total_injuries": statistics.mean(r["injuries"] for r in heal_all),
                       "worsen_mean_total_injuries": statistics.mean(r["injuries"] for r in bad_all),
                       "worsen_mean_clearances": statistics.mean(r["clearances"] for r in bad_all),
                       "worsen_mean_final_trust": statistics.mean(r["final_trust"] for r in bad_all)}
                out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
