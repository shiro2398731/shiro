"""Stage II S2-44: slowly worsening safety cue — does trust fall in time?"""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_cue_worsening_full_horizon as sim  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_cue_worsening_results.json"


def main():
    out = {"note": "Toy S2-44: cue good first 250 trials (noise.1), then correctness .9->0 over 300 trials; trust probes; 40 seeds; NOT live P2.",
           "rows": []}
    seeds = 40
    for mean in (10, 20, 40, 80):
        for interval in (20, 10**9):
            label = "probe20" if interval == 20 else "no_probe"
            rows = [sim(mean, probe_interval=interval, seed=s) for s in range(seeds)]
            row = {"mean_safe_window": mean, "mode": label, "seeds": seeds,
                   "ever_cleared_rate": sum(r["ever_cleared"] for r in rows) / len(rows),
                   "mean_clearances": statistics.mean(r["clearances"] for r in rows),
                   "mean_injury_good": statistics.mean(r["injury_good"] for r in rows),
                   "mean_injury_worsening": statistics.mean(r["injury_worsening"] for r in rows),
                   "mean_injury_bad": statistics.mean(r["injury_bad"] for r in rows),
                   "mean_total_injuries": statistics.mean(r["injuries"] for r in rows),
                   "mean_false_safe_injuries": statistics.mean(r["false_safe_injuries"] for r in rows),
                   "mean_final_trust": statistics.mean(r["final_trust"] for r in rows),
                   "mean_probes": statistics.mean(r["probes"] for r in rows)}
            out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
