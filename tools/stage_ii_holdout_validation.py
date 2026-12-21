"""Stage II holdout-seed validation (seeds 100-119) across key toy findings.

Read-only research; no live P2 changes and no LLM. Reuses existing candidate
simulators; output data/experiments/stage_ii_holdout_validation.json.
"""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.exploration_fatigue_research import sweep_exploration_stochastic  # noqa: E402
from src.L5_cognition.need_priority_research import harsh_tension_ablations, summarize_need_runs  # noqa: E402
from src.L5_cognition.relief_efficiency_research import (  # noqa: E402
    ENV_HEAVY_EFFICIENT, ENV_HEAVY_EXPENSIVE, summarize_relief,
)

OUT = ROOT / "data/experiments/stage_ii_holdout_validation.json"


def run_holdout(seeds=range(100, 120)) -> dict:
    seeds = list(seeds)
    expl = {p: sweep_exploration_stochastic(p, seeds=seeds)
            for p in ("always_explore", "energy_only", "curiosity_only", "fatigue_satiety")}
    need_base = {p: summarize_need_runs(p, seeds=seeds)
                 for p in ("fixed", "urgency", "adaptive_ratio")}
    harsh = harsh_tension_ablations(seeds=seeds)
    kw = dict(seeds=seeds, explore_prob=0.12, window_k=3, staleness_weight=0.15)
    relief = {
        "static_A": summarize_relief("learn_window_stale", ENV_HEAVY_EXPENSIVE, **kw),
        "static_B": summarize_relief("learn_window_stale", ENV_HEAVY_EFFICIENT, **kw),
        "A_to_B": summarize_relief("learn_window_stale", ENV_HEAVY_EXPENSIVE,
                                   env_after=ENV_HEAVY_EFFICIENT, switch_step=200, **kw),
        "B_to_A": summarize_relief("learn_window_stale", ENV_HEAVY_EFFICIENT,
                                   env_after=ENV_HEAVY_EXPENSIVE, switch_step=200, **kw),
    }
    return {"note": "Holdout seeds 100-119; toy/isolated only; no live P2 changes/LLM.",
            "seeds": [int(s) for s in seeds], "exploration": expl,
            "need_base": need_base, "harsh_ablation": harsh, "relief": relief}


def main():
    out = run_holdout()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", OUT.relative_to(ROOT))
    for p, d in out["exploration"].items():
        print("exploration", p, round(d["mean_low_energy_steps"], 2), d["total_crashes"],
              round(d["mean_final_energy"], 2))
    for p, d in out["need_base"].items():
        print("need_base", p, round(d["mean_tension"], 2), round(d["mean_low_energy_steps"], 2),
              round(d["mean_unmet_integral"], 2))
    for k, d in out["harsh_ablation"].items():
        print("harsh", k, round(d["mean_tension"], 2), round(d["mean_low_energy_steps"], 2),
              round(d["mean_high_tension_steps"], 2), round(d["mean_unmet_integral"], 2))
    for k, d in out["relief"].items():
        print("relief", k, round(d["mean_heavy_uses"], 1), round(d["mean_light_uses"], 1),
              round(d["mean_heavy_late"], 1), round(d["mean_light_late"], 1),
              round(d["mean_eff_heavy"], 2), round(d["mean_eff_light"], 2))


if __name__ == "__main__":
    main()
