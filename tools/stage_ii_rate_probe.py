"""Stage II S2-46: EMA success-rate based probe interval scheduling."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_adaptive_probe_trust as sim  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_rate_probe_results.json"


def main():
    out = {"note": "Toy S2-46: EMA success-rate probe interval (min5,max80,ema_init.7,alpha.3) vs exp backoff80/fixed20; heal vs worsen; 40 seeds; NOT live P2.",
           "rows": []}
    seeds = 40
    for mean in (10, 20, 40, 80):
        for label, kwargs in (
            ("fixed20", dict(initial_interval=20, max_interval=20, backoff=1.0, schedule_mode="backoff")),
            ("exp_max80", dict(initial_interval=20, max_interval=80, backoff=2.0, schedule_mode="backoff")),
            ("ema_rate_max80", dict(initial_interval=20, max_interval=80, min_interval=5, ema_init=0.7, ema_alpha=0.3, schedule_mode="ema_rate")),
        ):
            for mode in ("heal", "worsen"):
                rows = [sim(mean, mode=mode, seed=s, **kwargs) for s in range(seeds)]
                if mode == "heal":
                    cleared = [r for r in rows if r["cleared"]]
                    row = {"mean_safe_window": mean, "config": label, "mode": mode, "seeds": seeds,
                           "cleared_rate": len(cleared) / len(rows),
                           "mean_trials_to_clear": statistics.mean(r["trials_to_clear"] for r in cleared) if cleared else None,
                           "mean_injury_block": statistics.mean(r["injury_block"] for r in rows),
                           "mean_injury_post": statistics.mean(r["injury_post"] for r in rows),
                           "mean_total_injuries": statistics.mean(r["injuries"] for r in rows),
                           "mean_final_trust": statistics.mean(r["final_trust"] for r in rows),
                           "mean_final_interval": statistics.mean(r["final_interval"] for r in rows)}
                else:
                    row = {"mean_safe_window": mean, "config": label, "mode": mode, "seeds": seeds,
                           "mean_clearances": statistics.mean(r["clearances"] for r in rows),
                           "mean_injury_good": statistics.mean(r["injury_good"] for r in rows),
                           "mean_injury_worsening": statistics.mean(r["injury_worsening"] for r in rows),
                           "mean_injury_bad": statistics.mean(r["injury_bad"] for r in rows),
                           "mean_total_injuries": statistics.mean(r["injuries"] for r in rows),
                           "mean_final_trust": statistics.mean(r["final_trust"] for r in rows),
                           "mean_final_interval": statistics.mean(r["final_interval"] for r in rows)}
                out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
