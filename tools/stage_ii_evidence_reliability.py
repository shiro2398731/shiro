"""Stage II S2-26: reliability of safety evidence — K consecutive safe observations to trust."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_evidence_threshold  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_evidence_reliability_results.json"


def main():
    out = {"note": "Toy S2-26: K consecutive safe exposures needed to clear fear; injury resets streak; NOT live P2.",
           "rows": []}
    for k in (1, 2, 3, 5):
        for p in (0.0, 0.2, 0.5, 0.8):
            rows = [simulate_evidence_threshold(k, p, 100, s) for s in range(200)]
            cleared = [r for r in rows if r["cleared"]]
            row = {"required_consecutive": k, "danger_prob": p, "seeds": 200,
                   "cleared_rate": len(cleared) / len(rows),
                   "mean_trials_to_clear": statistics.mean(r["trials_to_clear"] for r in cleared) if cleared else None,
                   "mean_injuries_before_clear": statistics.mean(r["injuries_before_clear"] for r in rows)}
            out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
