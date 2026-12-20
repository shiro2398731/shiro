"""Stage II S2-42: low-frequency trust probes after distrust — escape lock-in safely?"""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_cue_trust_probe_random_windows as sim  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_trust_probe_results.json"


def main():
    out = {"note": "Toy S2-42: low-trust periodic probes every 10/20/40 trials; first 300 false-high; 40 seeds; NOT live P2.",
           "rows": []}
    seeds = 40
    for mean in (10, 20, 40, 80):
        for interval in (10, 20, 40):
            rows = [sim(mean, probe_interval=interval, seed=s) for s in range(seeds)]
            cleared = [r for r in rows if r["cleared"]]
            row = {"mean_safe_window": mean, "probe_interval": interval, "seeds": seeds,
                   "cleared_rate": len(cleared) / len(rows),
                   "mean_trials_to_clear": statistics.mean(r["trials_to_clear"] for r in cleared) if cleared else None,
                   "mean_injuries": statistics.mean(r["injuries"] for r in rows),
                   "mean_false_block_injuries": statistics.mean(r["false_block_injuries"] for r in rows),
                   "mean_post_block_injuries": statistics.mean(r["post_block_injuries"] for r in rows),
                   "mean_probes": statistics.mean(r["probes"] for r in rows),
                   "mean_final_trust": statistics.mean(r["final_trust"] for r in rows),
                   "mean_exposures": statistics.mean(r["exposures"] for r in rows)}
            out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
