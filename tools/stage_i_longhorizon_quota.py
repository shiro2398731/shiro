"""Stage I: long-horizon hybrid quota protection (old cumulative vs new peak)."""
from __future__ import annotations

import json
import pathlib
import random
import statistics
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.terrain import Attractor, StateSpace  # noqa: E402
from src.L5_cognition.memory_research import fold_to_capacity_tiered_quota  # noqa: E402
from tools.stage_i_longhorizon_importance import N0, ADD, CAP, CYCLES, SEEDS, build_seed, add_new  # noqa: E402


def hist_fn(a):
    return float(a._peak_surprise) * max(1, int(a._assigned))


def peak_fn(a):
    return float(a._peak_surprise)


CONFIGS = {
    "all_current_peak": [(1.0, peak_fn)],
    "all_historical_assigned": [(1.0, hist_fn)],
    "hybrid_75hist_25peak": [(0.75, hist_fn), (0.25, peak_fn)],
    "hybrid_50hist_50peak": [(0.50, hist_fn), (0.50, peak_fn)],
    "hybrid_25hist_75peak": [(0.25, hist_fn), (0.75, peak_fn)],
}


def main():
    out = {"n0": N0, "add_per_cycle": ADD, "capacity": CAP, "cycles": CYCLES,
           "seeds": SEEDS, "configs": list(CONFIGS), "results": []}
    for name, quotas in CONFIGS.items():
        rows = []
        for seed in range(SEEDS):
            rng = np.random.default_rng(seed + 3000); r = random.Random(seed + 55)
            ss, original_high, uid = build_seed(seed)
            trace = []
            for cyc in range(1, CYCLES + 1):
                ss._total_steps += 100
                uid = add_new(ss, rng, r, uid, cyc)
                measure = lambda: 1000 * len(ss.attractors())
                fold_to_capacity_tiered_quota(ss, measure, CAP * 1000, 0.25, quotas)
                trace.append(len({a.uid for a in ss.attractors()} & original_high))
            attrs = ss.attractors()
            rows.append({"original_high_retention": len({a.uid for a in attrs} & original_high) / len(original_high),
                         "high_peaks_kept": sum(1 for a in attrs if a._peak_surprise >= 5.0),
                         "new_high_kept": sum(1 for a in attrs if a._peak_surprise >= 5.0 and a.uid not in original_high),
                         "trace": trace})
        summary = {"config": name,
                   "original_high_retention_mean": statistics.mean(x["original_high_retention"] for x in rows),
                   "original_high_retention_std": statistics.stdev(x["original_high_retention"] for x in rows),
                   "high_peaks_kept_mean": statistics.mean(x["high_peaks_kept"] for x in rows),
                   "new_high_kept_mean": statistics.mean(x["new_high_kept"] for x in rows),
                   "trace_first_seed": rows[0]["trace"]}
        out["results"].append(summary)
        print(summary, flush=True)
    path = ROOT / "data/experiments/stage_i_longhorizon_quota_results.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", path)


if __name__ == "__main__":
    main()
