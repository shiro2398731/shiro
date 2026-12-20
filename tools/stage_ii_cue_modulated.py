"""Stage II S2-37: safety cue directly modulates waiting/approach (no window estimation)."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import (  # noqa: E402
    simulate_cue_modulated_cooldown_random_windows, simulate_online_cap_random_windows,
    simulate_random_safety_windows,
)

OUT = ROOT / "data/experiments/stage_ii_cue_modulated_results.json"


def main():
    out = {"note": "Toy S2-37: safety cue directly cancels/enforces waiting; cue_noise 0/.1/.2; 60 seeds; NOT live P2.",
           "rows": []}
    seeds = 60
    for mean in (10, 20, 40, 80):
        for noise in (0.0, 0.1, 0.2):
            rows = [simulate_cue_modulated_cooldown_random_windows(mean, cue_noise=noise, seed=s)
                    for s in range(seeds)]
            cleared = [r for r in rows if r["cleared"]]
            row = {"mean_safe_window": mean, "strategy": f"cue_modulated_noise{noise}", "seeds": seeds,
                   "cleared_rate": len(cleared) / len(rows),
                   "mean_trials_to_clear": statistics.mean(r["trials_to_clear"] for r in cleared) if cleared else None,
                   "mean_injuries": statistics.mean(r["injuries"] for r in rows),
                   "mean_rested": statistics.mean(r["rested_trials"] for r in rows),
                   "mean_exposures": statistics.mean(r["exposures"] for r in rows)}
            out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
        for label, make in (("online_streak", lambda s: simulate_online_cap_random_windows(mean, seed=s)),
                            ("fixed15", lambda s: simulate_random_safety_windows("fixed", mean, cooldown_fixed=15, seed=s)),
                            ("adaptive60", lambda s: simulate_random_safety_windows("adaptive", mean, max_cooldown=60, seed=s))):
            rows = [make(s) for s in range(seeds)]
            cleared = [r for r in rows if r["cleared"]]
            row = {"mean_safe_window": mean, "strategy": label, "seeds": seeds,
                   "cleared_rate": len(cleared) / len(rows),
                   "mean_trials_to_clear": statistics.mean(r["trials_to_clear"] for r in cleared) if cleared else None,
                   "mean_injuries": statistics.mean(r["injuries"] for r in rows),
                   "mean_rested": statistics.mean(r["rested_trials"] for r in rows),
                   "mean_exposures": statistics.mean(r["exposures"] for r in rows)}
            out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
