"""Stage II S2-35: elapsed-time (uncensored) interval estimate -> dynamic cooldown cap."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import (  # noqa: E402
    simulate_elapsed_time_cap_random_windows, simulate_online_cap_random_windows,
    simulate_random_safety_windows,
)

OUT = ROOT / "data/experiments/stage_ii_elapsed_cap_results.json"


def main():
    out = {"note": "Toy S2-35: cap from EMA of elapsed trials between injuries vs safe-streak cap/fixed/unbounded; 60 seeds; NOT live P2.",
           "rows": []}
    seeds = 60
    for mean in (10, 20, 40, 80):
        configs = [("elapsed", None), ("online_streak", None), ("fixed15", None), ("adaptive60", None)]
        for kind, _ in configs:
            if kind == "elapsed":
                rows = [simulate_elapsed_time_cap_random_windows(mean, seed=s) for s in range(seeds)]
                est_key = "est_interval_final"
            elif kind == "online_streak":
                rows = [simulate_online_cap_random_windows(mean, seed=s) for s in range(seeds)]
                est_key = "est_safe_run_final"
            elif kind == "fixed15":
                rows = [simulate_random_safety_windows("fixed", mean, cooldown_fixed=15, seed=s) for s in range(seeds)]
                est_key = None
            else:
                rows = [simulate_random_safety_windows("adaptive", mean, max_cooldown=60, seed=s) for s in range(seeds)]
                est_key = None
            cleared = [r for r in rows if r["cleared"]]
            row = {"mean_safe_window": mean, "strategy": kind, "seeds": seeds,
                   "cleared_rate": len(cleared) / len(rows),
                   "mean_trials_to_clear": statistics.mean(r["trials_to_clear"] for r in cleared) if cleared else None,
                   "mean_injuries": statistics.mean(r["injuries"] for r in rows),
                   "mean_rested": statistics.mean(r["rested_trials"] for r in rows),
                   "mean_cap_final": statistics.mean(r["cap_final"] for r in rows) if "cap_final" in rows[0] else None,
                   "mean_est_final": statistics.mean(r[est_key] for r in rows) if est_key else None}
            out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
