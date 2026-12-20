"""Stage II S2-39: confirmation requirement K adapts to cue reliability history."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_cue_adaptive_confirmation_random_windows as sim  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_adaptive_confirmation_results.json"


def main():
    out = {"note": "Toy S2-39: K rises on false-safe injury, falls after successes; cue_noise 0/.1/.2/.3; 60 seeds; NOT live P2.",
           "rows": []}
    seeds = 60
    for mean in (10, 20, 40, 80):
        for noise in (0.0, 0.1, 0.2, 0.3):
            rows = [sim(mean, cue_noise=noise, seed=s) for s in range(seeds)]
            cleared = [r for r in rows if r["cleared"]]
            row = {"mean_safe_window": mean, "cue_noise": noise, "seeds": seeds,
                   "cleared_rate": len(cleared) / len(rows),
                   "mean_trials_to_clear": statistics.mean(r["trials_to_clear"] for r in cleared) if cleared else None,
                   "mean_injuries": statistics.mean(r["injuries"] for r in rows),
                   "mean_false_safe_injuries": statistics.mean(r["false_safe_injuries"] for r in rows),
                   "mean_exposures": statistics.mean(r["exposures"] for r in rows),
                   "mean_rested": statistics.mean(r["rested_trials"] for r in rows),
                   "mean_final_k": statistics.mean(r["final_confirm_k"] for r in rows)}
            out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
