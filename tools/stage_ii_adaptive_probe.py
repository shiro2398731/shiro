"""Stage II S2-45: adaptive probe-interval backoff under healing and worsening cues."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_adaptive_probe_trust as sim  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_adaptive_probe_results.json"


def main():
    out = {"note": "Toy S2-45: probe interval backs off x2 on failure, max 320 or fixed 20; heal vs worsen; 40 seeds; NOT live P2.",
           "rows": []}
    seeds = 40
    configs = [("fixed20", 20, 20, 1.0), ("backoff_max80", 20, 80, 2.0), ("backoff_max320", 20, 320, 2.0)]
    for mean in (10, 20, 40, 80):
        for label, init, maxi, bo in configs:
            for mode in ("heal", "worsen"):
                rows = [sim(mean, mode=mode, initial_interval=init, max_interval=maxi, backoff=bo, seed=s)
                        for s in range(seeds)]
                if mode == "heal":
                    cleared = [r for r in rows if r["cleared"]]
                    row = {"mean_safe_window": mean, "config": label, "mode": mode, "seeds": seeds,
                           "cleared_rate": len(cleared) / len(rows),
                           "mean_trials_to_clear": statistics.mean(r["trials_to_clear"] for r in cleared) if cleared else None,
                           "mean_injury_block": statistics.mean(r["injury_block"] for r in rows),
                           "mean_injury_post": statistics.mean(r["injury_post"] for r in rows),
                           "mean_total_injuries": statistics.mean(r["injuries"] for r in rows),
                           "mean_final_trust": statistics.mean(r["final_trust"] for r in rows),
                           "mean_final_interval": statistics.mean(r["final_interval"] for r in rows),
                           "mean_probes": statistics.mean(r["probes"] for r in rows)}
                else:
                    row = {"mean_safe_window": mean, "config": label, "mode": mode, "seeds": seeds,
                           "ever_cleared_rate": sum(r["ever_cleared"] for r in rows) / len(rows),
                           "mean_clearances": statistics.mean(r["clearances"] for r in rows),
                           "mean_injury_good": statistics.mean(r["injury_good"] for r in rows),
                           "mean_injury_worsening": statistics.mean(r["injury_worsening"] for r in rows),
                           "mean_injury_bad": statistics.mean(r["injury_bad"] for r in rows),
                           "mean_total_injuries": statistics.mean(r["injuries"] for r in rows),
                           "mean_final_trust": statistics.mean(r["final_trust"] for r in rows),
                           "mean_final_interval": statistics.mean(r["final_interval"] for r in rows),
                           "mean_probes": statistics.mean(r["probes"] for r in rows)}
                out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
