"""Stage II S2-28: adaptive cooldown (gradual desensitization) vs fixed cooldown vs force."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_adaptive_cooldown  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_adaptive_cooldown_results.json"


def main():
    out = {"note": "Toy S2-28: K=3 safe needed; adaptive cooldown (safe*.7, injury*1.5) vs fixed15 vs force; NOT live P2.",
           "rows": []}
    for strategy in ("force", "fixed", "adaptive"):
        for p in (0.0, 0.2, 0.5, 0.8):
            rows = [simulate_adaptive_cooldown(strategy, p, seed=s) for s in range(200)]
            cleared = [r for r in rows if r["cleared"]]
            row = {"strategy": strategy, "danger_prob": p,
                   "cleared_rate": len(cleared) / len(rows),
                   "mean_trials_to_clear": statistics.mean(r["trials_to_clear"] for r in cleared) if cleared else None,
                   "mean_exposures": statistics.mean(r["exposures"] for r in rows),
                   "mean_injuries": statistics.mean(r["injuries"] for r in rows),
                   "mean_rested_trials": statistics.mean(r["rested_trials"] for r in rows)}
            out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
