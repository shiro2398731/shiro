"""Stage II S2-34: online data-driven cap for adaptive cooldown."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import (  # noqa: E402
    simulate_online_cap_random_windows, simulate_random_safety_windows,
)

OUT = ROOT / "data/experiments/stage_ii_online_cap_results.json"


def main():
    out = {"note": "Toy S2-34: cap from online EMA of safe-run length vs fixed caps/unbounded; random safe windows; 60 seeds; NOT live P2.",
           "rows": []}
    seeds = 60
    for mean in (10, 20, 40, 80):
        configs = [("online_cap", None), ("fixed_cap", 8), ("fixed_cap", 15), ("adaptive_cap", 60)]
        for kind, cap in configs:
            if kind == "online_cap":
                rows = [simulate_online_cap_random_windows(mean, seed=s) for s in range(seeds)]
                label = "online_cap"
            elif kind == "fixed_cap":
                rows = [simulate_random_safety_windows("fixed", mean, cooldown_fixed=cap, seed=s)
                        for s in range(seeds)]
                label = f"fixed_{cap}"
            else:
                rows = [simulate_random_safety_windows("adaptive", mean, max_cooldown=cap, seed=s)
                        for s in range(seeds)]
                label = f"adaptive_cap{cap}"
            cleared = [r for r in rows if r["cleared"]]
            row = {"mean_safe_window": mean, "strategy": label, "seeds": seeds,
                   "cleared_rate": len(cleared) / len(rows),
                   "mean_trials_to_clear": statistics.mean(r["trials_to_clear"] for r in cleared) if cleared else None,
                   "mean_injuries": statistics.mean(r["injuries"] for r in rows),
                   "mean_rested": statistics.mean(r["rested_trials"] for r in rows),
                   "mean_cap_final": statistics.mean(r["cap_final"] for r in rows) if "cap_final" in rows[0] else None,
                   "mean_est_safe_run": statistics.mean(r["est_safe_run_final"] for r in rows) if "est_safe_run_final" in rows[0] else None}
            out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
