"""Stage I: long-horizon churn with cumulative-importance protection scores."""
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
from src.L5_cognition.memory_research import fold_to_capacity_tiered_score  # noqa: E402

N0 = 200; ADD = 50; CAP = 150; CYCLES = 5; DIM = 8; SEEDS = 20


def build_seed(seed):
    rng = np.random.default_rng(seed + 9000); r = random.Random(seed)
    ss = StateSpace(dim=DIM); step = 10000; ss._total_steps = step
    original_high = set(); uid = 0
    for i in range(N0):
        uid += 1
        a = Attractor(mu=np.full(DIM, 0.01 * i), amp=0.5, scale=1.0); a.uid = uid
        high = i < N0 // 4
        a._peak_surprise = float(rng.uniform(5.0, 12.0)) if high else float(rng.uniform(0.05, 0.3))
        if high: original_high.add(uid)
        a._assigned = r.randint(4, 30); a._born_step = 0
        a._last_seen_step = step - (r.randint(6000, 9800) if high else r.randint(500, 5000))
        ss._attractors.append(a)
    return ss, original_high, uid


def add_new(ss, rng, r, uid, cycle):
    step = ss._total_steps
    for j in range(ADD):
        uid += 1
        a = Attractor(mu=np.zeros(DIM), amp=0.5, scale=1.0); a.uid = uid
        high = rng.random() < 0.25
        a._peak_surprise = float(rng.uniform(5.0, 12.0)) if high else float(rng.uniform(0.05, 0.3))
        a._assigned = r.randint(1, 5); a._born_step = step + cycle * 100 + j
        a._last_seen_step = step + cycle * 100 + j
        ss._attractors.append(a)
    return uid


SCORES = {
    "peak": lambda a: float(a._peak_surprise),
    "peak_x_log1p_assigned": lambda a: float(a._peak_surprise) * np.log1p(max(0, int(a._assigned))),
    "peak_x_assigned": lambda a: float(a._peak_surprise) * max(0, int(a._assigned)),
    "peak_x_log1p_assigned_x_age": lambda a: float(a._peak_surprise) * np.log1p(max(0, int(a._assigned)))
        * (1.0 + max(0, int(ss._total_steps) - int(a._born_step)))
}


def main():
    global ss  # for age score
    out = {"n0": N0, "add_per_cycle": ADD, "capacity": CAP, "cycles": CYCLES, "seeds": SEEDS,
           "scores": list(SCORES), "results": []}
    for name, score_fn in SCORES.items():
        rows = []
        for seed in range(SEEDS):
            rng = np.random.default_rng(seed + 3000); r = random.Random(seed + 55)
            ss, original_high, uid = build_seed(seed)
            trace = []
            for cyc in range(1, CYCLES + 1):
                ss._total_steps += 100
                uid = add_new(ss, rng, r, uid, cyc)
                measure = lambda: 1000 * len(ss.attractors())
                fold_to_capacity_tiered_score(ss, measure, CAP * 1000, 0.25, score_fn)
                trace.append(len({a.uid for a in ss.attractors()} & original_high))
            attrs = ss.attractors()
            rows.append({"original_high_retention": len({a.uid for a in attrs} & original_high) / len(original_high),
                         "high_peaks_kept": sum(1 for a in attrs if a._peak_surprise >= 5.0),
                         "new_high_kept": sum(1 for a in attrs if a._peak_surprise >= 5.0 and a.uid not in original_high),
                         "trace": trace})
        summary = {"score": name,
                   "original_high_retention_mean": statistics.mean(x["original_high_retention"] for x in rows),
                   "original_high_retention_std": statistics.stdev(x["original_high_retention"] for x in rows),
                   "high_peaks_kept_mean": statistics.mean(x["high_peaks_kept"] for x in rows),
                   "new_high_kept_mean": statistics.mean(x["new_high_kept"] for x in rows),
                   "trace_first_seed": rows[0]["trace"]}
        out["results"].append(summary)
        print(summary, flush=True)
    path = ROOT / "data/experiments/stage_i_longhorizon_importance_results.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", path)


if __name__ == "__main__":
    main()
