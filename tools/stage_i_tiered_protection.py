"""Stage I: compare capacity folding with a hard protected surprise tier."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.memory_research import (  # noqa: E402
    fold_to_capacity_curve, fold_to_capacity_tiered, retention_summary,
)
from tools.stage_i_capacity_forgetting import (  # noqa: E402
    BUDGET_KEEP, N, SCENARIOS, population, space_from_pop,
)

POLICIES = ("recency", "curve", "tiered10", "tiered25")


def run_policy(scenario, seed, keep, policy):
    pop = population(seed, scenario)
    ss, tmp, rows = space_from_pop(pop)
    try:
        budget = int(keep * len(ss.attractors())) * 1000
        measure = lambda: 1000 * len(ss.attractors())
        if policy == "recency":
            ss.fold_to_capacity(measure, budget_bytes=budget)
        elif policy == "curve":
            fold_to_capacity_curve(ss, measure, budget)
        elif policy == "tiered10":
            fold_to_capacity_tiered(ss, measure, budget, protected_fraction=0.10)
        elif policy == "tiered25":
            fold_to_capacity_tiered(ss, measure, budget, protected_fraction=0.25)
        summary = retention_summary(rows, ss)
        summary.update({"n_after": len(ss.attractors())})
        return summary
    finally:
        if ss.external_memory is not None:
            ss.external_memory.close()
        tmp.cleanup()


def main():
    results = []
    for scenario in SCENARIOS:
        for keep in BUDGET_KEEP:
            for policy in POLICIES:
                rows = [run_policy(scenario, seed, keep, policy) for seed in range(20)]
                hr = [r["high_retention"] for r in rows]
                kr = [r["keep_fraction"] for r in rows]
                row = {"scenario": scenario, "keep_budget": keep, "policy": policy,
                       "seeds": len(rows),
                       "high_retention_mean": statistics.mean(hr),
                       "high_retention_std": statistics.stdev(hr),
                       "keep_fraction_mean": statistics.mean(kr),
                       "n_after_mean": statistics.mean(r["n_after"] for r in rows)}
                results.append(row)
                print(f"{scenario:13s} keep={keep:.2f} {policy:8s} "
                      f"high_ret={row['high_retention_mean']:.3f}±{row['high_retention_std']:.3f} "
                      f"keep={row['keep_fraction_mean']:.3f} n_after={row['n_after_mean']:.1f}",
                      flush=True)
    out = ROOT / "data/experiments/stage_i_tiered_protection_results.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"config": {"n": N, "seeds": 20, "scenarios": SCENARIOS,
                                           "budgets": BUDGET_KEEP, "policies": POLICIES},
                                        "results": results}, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    print("saved", out)


if __name__ == "__main__":
    main()
