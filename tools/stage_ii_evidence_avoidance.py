"""Stage II S2-27: evidence threshold + avoidance/rest after injury."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_evidence_with_avoidance  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_evidence_avoidance_results.json"


def main():
    out = {"note": "Toy S2-27: K=3 consecutive safe needed; force vs stop vs rest_retry; NOT live P2.",
           "rows": []}
    configs = [("force", 0), ("stop", 0), ("rest_retry", 5), ("rest_retry", 15)]
    for strat, cd in configs:
        for p in (0.0, 0.2, 0.5, 0.8):
            rows = [simulate_evidence_with_avoidance(strat, 3, p, cd, 100, s) for s in range(200)]
            cleared = [r for r in rows if r["cleared"]]
            row = {"strategy": strat, "cooldown": cd, "danger_prob": p,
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
