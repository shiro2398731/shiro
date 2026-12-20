"""Stage II S2-43: slowly recovering safety cue (heal_span) with trust probes."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_cue_trust_probe_random_windows as sim  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_cue_drift_recovery_results.json"


def main():
    out = {"note": "Toy S2-43: false-high 300 trials; then cue reliability rises 0->.9 over heal_span 300/600; trust probes; 40 seeds; NOT live P2.",
           "rows": []}
    seeds = 40
    configs = [(0, 20), (300, 10), (300, 20), (300, 40), (600, 10), (600, 20), (600, 40)]
    for mean in (10, 20, 40, 80):
        for heal, interval in configs:
            rows = [sim(mean, probe_interval=interval, heal_span=heal, seed=s) for s in range(seeds)]
            cleared = [r for r in rows if r["cleared"]]
            row = {"mean_safe_window": mean, "heal_span": heal, "probe_interval": interval, "seeds": seeds,
                   "cleared_rate": len(cleared) / len(rows),
                   "mean_trials_to_clear": statistics.mean(r["trials_to_clear"] for r in cleared) if cleared else None,
                   "mean_false_block_injuries": statistics.mean(r["false_block_injuries"] for r in rows),
                   "mean_transition_injuries": statistics.mean(r["transition_injuries"] for r in rows),
                   "mean_post_block_injuries": statistics.mean(r["post_block_injuries"] for r in rows),
                   "mean_total_injuries": statistics.mean(r["injuries"] for r in rows),
                   "mean_final_trust": statistics.mean(r["final_trust"] for r in rows),
                   "mean_probes": statistics.mean(r["probes"] for r in rows)}
            out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
