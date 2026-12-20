"""Stage II S2-29: recovery of trust after a dangerous environment becomes safe."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_adaptive_cooldown  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_cooldown_recovery_results.json"


def summarize(rows):
    cleared = [r for r in rows if r["cleared"]]
    after = [r for r in cleared if r["cleared_after_safety_switch"]]
    return {
        "seeds": len(rows), "cleared_rate": len(cleared) / len(rows),
        "cleared_after_switch_rate": len(after) / len(rows),
        "mean_trials_to_clear_all": statistics.mean(r["trials_to_clear"] for r in cleared) if cleared else None,
        "mean_trials_to_clear_after_switch": statistics.mean(r["trials_to_clear"] for r in after) if after else None,
        "mean_injuries": statistics.mean(r["injuries"] for r in rows),
        "mean_exposures": statistics.mean(r["exposures"] for r in rows),
        "mean_rested": statistics.mean(r["rested_trials"] for r in rows),
    }


def main():
    out = {"note": "Toy S2-29: danger p=.8 for first 100 trials, then safe p=0; K=3 safe clears; NOT live P2.", "rows": []}
    for p_first in (0.8, 0.5):
        for strategy in ("force", "fixed", "adaptive"):
            rows = [simulate_adaptive_cooldown(strategy, p_first, max_trials=240,
                                                seed=s, safe_after=100) for s in range(200)]
            row = {"p_danger_first": p_first, "strategy": strategy, **summarize(rows)}
            out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
