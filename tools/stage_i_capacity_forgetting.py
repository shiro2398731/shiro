"""Stage I Monte Carlo: capacity folding by recency vs surprise-weighted curve."""
from __future__ import annotations

import json
import pathlib
import random
import statistics
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.terrain import Attractor, StateSpace  # noqa: E402
from src.L5_cognition.memory_research import (  # noqa: E402
    fold_to_capacity_curve, retention_summary,
)
from src.common.external_memory import ExternalMemory  # noqa: E402

SCENARIOS = ("orthogonal", "old_vivid", "recent_vivid")
BUDGET_KEEP = (0.8, 0.5, 0.25)
N = 200
NOW = 10000


def population(seed: int, scenario: str, n: int = N) -> list[dict]:
    rng = random.Random(seed)
    out = []
    high_n = n // 4
    for i in range(n):
        is_high = i < high_n
        dt = rng.uniform(500, 9500)
        peak = float(np.exp(rng.gauss(np.log(0.2), 0.35)))
        if scenario == "old_vivid" and is_high:
            dt = rng.uniform(6000, 9800)
            peak = rng.uniform(5.0, 12.0)
        elif scenario == "recent_vivid" and is_high:
            dt = rng.uniform(200, 1800)
            peak = rng.uniform(5.0, 12.0)
        elif scenario == "orthogonal" and is_high:
            peak = rng.uniform(5.0, 12.0)
        assigned = rng.randint(4, 40)
        out.append({"uid": i + 1, "dt": float(dt), "peak": float(peak),
                    "assigned": assigned, "born": 0})
    return out


def space_from_pop(pop: list[dict]) -> tuple[StateSpace, object, list[dict]]:
    ss = StateSpace(dim=8)
    ss._total_steps = NOW
    tmp = tempfile.TemporaryDirectory()
    ss.external_memory = ExternalMemory(pathlib.Path(tmp.name) / "folded.jsonl")
    rows = []
    for k, p in enumerate(pop):
        a = Attractor(mu=np.full(8, 0.01 * k), amp=0.5)
        a.uid = p["uid"]
        a._assigned = p["assigned"]
        a._born_step = p["born"]
        a._last_seen_step = NOW - int(p["dt"])
        a._peak_surprise = p["peak"]
        ss._attractors.append(a)
        rows.append({"uid": p["uid"], "_peak_surprise": p["peak"], "dt": p["dt"],
                     "assigned": p["assigned"]})
    return ss, tmp, rows


def run(scenario, seed, keep_fraction, policy):
    pop = population(seed, scenario)
    ss, tmp, rows = space_from_pop(pop)
    try:
        budget = int(keep_fraction * len(ss.attractors())) * 1000
        measure = lambda: 1000 * len(ss.attractors())
        if policy == "recency":
            removed = ss.fold_to_capacity(measure, budget_bytes=budget)
        else:
            removed = fold_to_capacity_curve(ss, measure, budget_bytes=budget)
        summary = retention_summary(rows, ss)
        summary.update({"removed": removed, "n_after": len(ss.attractors()),
                        "budget_keep": keep_fraction})
        return summary
    finally:
        if ss.external_memory is not None:
            ss.external_memory.close()
        tmp.cleanup()


def main():
    results = []
    for scenario in SCENARIOS:
        for keep in BUDGET_KEEP:
            for policy in ("recency", "curve"):
                summaries = [run(scenario, seed, keep, policy) for seed in range(20)]
                hr = [s["high_retention"] for s in summaries]
                kr = [s["keep_fraction"] for s in summaries]
                mpr = [s["mean_peak_removed"] for s in summaries]
                mpk = [s["mean_peak_kept"] for s in summaries]
                row = {"scenario": scenario, "keep_budget": keep, "policy": policy,
                       "seeds": len(summaries),
                       "high_retention_mean": statistics.mean(hr),
                       "high_retention_std": statistics.stdev(hr),
                       "keep_fraction_mean": statistics.mean(kr),
                       "mean_peak_removed": statistics.mean(mpr),
                       "mean_peak_kept": statistics.mean(mpk)}
                results.append(row)
                print(f"{scenario:13s} keep={keep:.2f} {policy:7s} "
                      f"high_ret={row['high_retention_mean']:.3f}±{row['high_retention_std']:.3f} "
                      f"keep={row['keep_fraction_mean']:.3f} "
                      f"peak_kept={row['mean_peak_kept']:.2f} removed={row['mean_peak_removed']:.2f}")
    out = ROOT / "data/experiments/stage_i_capacity_forgetting_results.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"config": {"n": N, "seeds": 20, "scenarios": SCENARIOS,
                                           "budgets": BUDGET_KEEP}, "results": results},
                                      ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", out)


if __name__ == "__main__":
    main()
