"""Stage II S2-38: confirmation-gated safety cue modulation under cue noise."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_cue_verified_cooldown_random_windows  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_cue_verified_results.json"


def main():
    out = {"note": "Toy S2-38: high cue must persist confirm_steps to cancel waiting; cue_noise 0/.1/.2/.3; 60 seeds; NOT live P2.",
           "rows": []}
    seeds = 60
    for mean in (10, 20, 40, 80):
        for confirm in (1, 2, 3):
            for noise in (0.0, 0.1, 0.2, 0.3):
                rows = [simulate_cue_verified_cooldown_random_windows(mean, cue_noise=noise, confirm_steps=confirm, seed=s)
                        for s in range(seeds)]
                cleared = [r for r in rows if r["cleared"]]
                row = {"mean_safe_window": mean, "confirm_steps": confirm, "cue_noise": noise,
                       "seeds": seeds, "cleared_rate": len(cleared) / len(rows),
                       "mean_trials_to_clear": statistics.mean(r["trials_to_clear"] for r in cleared) if cleared else None,
                       "mean_injuries": statistics.mean(r["injuries"] for r in rows),
                       "mean_exposures": statistics.mean(r["exposures"] for r in rows),
                       "mean_rested": statistics.mean(r["rested_trials"] for r in rows)}
                out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
