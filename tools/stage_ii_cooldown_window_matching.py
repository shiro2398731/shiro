"""Stage II S2-32: cooldown step vs random safe-window length matching."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_random_safety_windows  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_cooldown_window_matching_results.json"


def main():
    out = {"note": "Toy S2-32: random safe windows mean 10/20/40/80; fixed cooldown grid; 60 seeds; NOT live P2.",
           "rows": []}
    seeds = 60
    for mean in (10, 20, 40, 80):
        for cd in (2, 4, 6, 8, 10, 12, 15, 20, 30):
            rows = [simulate_random_safety_windows("fixed", mean, cooldown_fixed=cd, seed=s)
                    for s in range(seeds)]
            cleared = [r for r in rows if r["cleared"]]
            row = {"mean_safe_window": mean, "cooldown": cd, "seeds": seeds,
                   "cleared_rate": len(cleared) / len(rows),
                   "mean_trials_to_clear": statistics.mean(r["trials_to_clear"] for r in cleared) if cleared else None,
                   "mean_injuries": statistics.mean(r["injuries"] for r in rows),
                   "mean_rested": statistics.mean(r["rested_trials"] for r in rows)}
            out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
