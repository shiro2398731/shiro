"""Stage II S2-31: unpredictable (uniform random-length) safety windows."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_random_safety_windows  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_random_windows_results.json"


def main():
    out = {"note": "Toy S2-31: initial danger100; safe windows random U(1,2*mean-1); danger blocks60; total1500; NOT live P2.",
           "rows": []}
    for mean in (10, 20, 40, 80):
        for strategy in ("force", "fixed", "adaptive"):
            rows = [simulate_random_safety_windows(strategy, mean, seed=s) for s in range(100)]
            cleared = [r for r in rows if r["cleared"]]
            row = {"mean_safe_window": mean, "strategy": strategy,
                   "cleared_rate": len(cleared) / len(rows),
                   "cleared_in_safe_window_rate": sum(r["cleared_in_safe_window"] for r in cleared) / len(rows),
                   "mean_trials_to_clear": statistics.mean(r["trials_to_clear"] for r in cleared) if cleared else None,
                   "mean_injuries": statistics.mean(r["injuries"] for r in rows),
                   "mean_rested": statistics.mean(r["rested_trials"] for r in rows),
                   "mean_safe_windows_seen": statistics.mean(r["safe_windows_seen"] for r in rows),
                   "mean_safe_duration_seen": statistics.mean(r["mean_safe_duration_seen"] for r in rows)}
            out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
