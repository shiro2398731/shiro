"""Stage II S2-41: cue trust learning / exit under persistent false cue."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import (  # noqa: E402
    simulate_cue_trust_random_windows, simulate_persistent_false_cue_random_windows,
)

OUT = ROOT / "data/experiments/stage_ii_cue_trust_results.json"


def main():
    out = {"note": "Toy S2-41: cue trust rises on safe high-cue outcomes, drops on false-safe injury; first 300 trials false-high; 40 seeds; NOT live P2.",
           "rows": []}
    seeds = 40
    for mean in (10, 20, 40, 80):
        rows = [simulate_cue_trust_random_windows(mean, seed=s) for s in range(seeds)]
        cleared = [r for r in rows if r["cleared"]]
        trust_row = {"mean_safe_window": mean, "strategy": "cue_trust", "seeds": seeds,
                     "cleared_rate": len(cleared) / len(rows),
                     "mean_trials_to_clear": statistics.mean(r["trials_to_clear"] for r in cleared) if cleared else None,
                     "mean_injuries": statistics.mean(r["injuries"] for r in rows),
                     "mean_false_block_injuries": statistics.mean(r["false_block_injuries"] for r in rows),
                     "mean_post_block_injuries": statistics.mean(r["post_block_injuries"] for r in rows),
                     "mean_exposures": statistics.mean(r["exposures"] for r in rows),
                     "mean_final_trust": statistics.mean(r["final_trust"] for r in rows)}
        out["rows"].append(trust_row); print(json.dumps(trust_row, ensure_ascii=False))
        for label, mode, fk in (("adaptiveK", "adaptive", 0), ("fixedK3", "fixed", 3)):
            rows2 = [simulate_persistent_false_cue_random_windows(mean, k_mode=mode, fixed_k=fk, seed=s)
                     for s in range(seeds)]
            cleared2 = [r for r in rows2 if r["cleared"]]
            row = {"mean_safe_window": mean, "strategy": label, "seeds": seeds,
                   "cleared_rate": len(cleared2) / len(rows2),
                   "mean_trials_to_clear": statistics.mean(r["trials_to_clear"] for r in cleared2) if cleared2 else None,
                   "mean_injuries": statistics.mean(r["injuries"] for r in rows2),
                   "mean_false_block_injuries": statistics.mean(r["false_block_injuries"] for r in rows2),
                   "mean_post_block_injuries": statistics.mean(r["post_block_injuries"] for r in rows2),
                   "mean_exposures": statistics.mean(r["exposures"] for r in rows2),
                   "mean_final_trust": None}
            out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
