"""Larger fresh-seed validation (seeds 1000-1099) with mean/95% CI for key toy claims."""
from __future__ import annotations

import json
import math
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.exploration_fatigue_research import simulate_exploration_stochastic  # noqa: E402
from src.L5_cognition.need_priority_research import simulate_need_priority  # noqa: E402
from src.L5_cognition.relief_efficiency_research import (  # noqa: E402
    ENV_HEAVY_EFFICIENT, ENV_HEAVY_EXPENSIVE, simulate_relief,
)

OUT = ROOT / "data/experiments/stage_ii_large_validation.json"


def ci_summary(values) -> dict:
    xs = [float(v) for v in values]
    n = len(xs)
    if not n:
        return {"n": 0}
    m = statistics.fmean(xs)
    sd = statistics.stdev(xs) if n > 1 else 0.0
    ci = 1.96 * sd / math.sqrt(n) if n > 1 else 0.0
    return {"n": n, "mean": m, "sd": sd, "ci95_low": m - ci, "ci95_high": m + ci,
            "min": min(xs), "max": max(xs)}


def summarize_metrics(runs, getter) -> dict:
    if not runs:
        return {}
    keys = list(getter(runs[0]).keys())
    return {k: ci_summary([getter(r)[k] for r in runs]) for k in keys}


def _expl_metrics(r):
    return {"low_energy_steps": r.low_energy_steps, "crashes": r.crashes,
            "final_energy": r.energy, "explores": r.explores, "novelty_total": r.novelty_total}


def _need_metrics(r):
    return {"tension": r.tension, "energy": r.energy, "low_energy_steps": r.low_energy_steps,
            "unmet_integral": r.unmet_integral, "crashes": r.crashes,
            "high_tension_steps": r.high_tension_steps}


def _relief_metrics(r):
    return {"energy": r.energy, "tension": r.tension,
            "low_energy_steps": r.low_energy_steps, "crashes": r.crashes,
            "reliefs": r.reliefs, "rests": r.rests,
            "heavy_uses": r.heavy_uses, "light_uses": r.light_uses,
            "heavy_early": r.heavy_early, "light_early": r.light_early,
            "heavy_late": r.heavy_late, "light_late": r.light_late,
            "eff_heavy": r.eff_heavy, "eff_light": r.eff_light}


def run_large(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    out = {"note": "Fresh seeds 1000-1099; isolated toy validation; no live P2/LLM.", "seeds": seeds}

    expl = {}
    for p in ("always_explore", "energy_only", "curiosity_only", "fatigue_satiety"):
        runs = [simulate_exploration_stochastic(p, seed=s) for s in seeds]
        expl[p] = summarize_metrics(runs, _expl_metrics)
    out["exploration"] = expl

    need = {}
    for p in ("fixed", "urgency", "adaptive_ratio"):
        runs = [simulate_need_priority(p, seed=s) for s in seeds]
        need[p] = summarize_metrics(runs, _need_metrics)
    out["need_base"] = need

    kw = dict(explore_prob=0.12, window_k=3, staleness_weight=0.15)
    scenarios = {
        "static_A": (ENV_HEAVY_EXPENSIVE, {}),
        "static_B": (ENV_HEAVY_EFFICIENT, {}),
        "A_to_B": (ENV_HEAVY_EXPENSIVE, dict(env_after=ENV_HEAVY_EFFICIENT, switch_step=200)),
        "B_to_A": (ENV_HEAVY_EFFICIENT, dict(env_after=ENV_HEAVY_EXPENSIVE, switch_step=200)),
    }
    relief = {}
    for name, (env, extra) in scenarios.items():
        runs = [simulate_relief("learn_window_stale", env, seed=s, **extra, **kw) for s in seeds]
        relief[name] = summarize_metrics(runs, _relief_metrics)
    out["relief"] = relief
    return out


def main():
    out = run_large()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", OUT.relative_to(ROOT))
    for p, m in out["exploration"].items():
        print("expl", p, "lowE", round(m["low_energy_steps"]["mean"], 2), m["low_energy_steps"]["ci95_low"], m["low_energy_steps"]["ci95_high"],
              "crashes_sum", round(m["crashes"]["mean"] * len(out["seeds"]), 1), "E", round(m["final_energy"]["mean"], 2))
    for p, m in out["need_base"].items():
        print("need", p, "T", round(m["tension"]["mean"], 3), round(m["tension"]["ci95_low"], 3), round(m["tension"]["ci95_high"], 3),
              "lowE", round(m["low_energy_steps"]["mean"], 2), "unmet", round(m["unmet_integral"]["mean"], 3))
    for k, m in out["relief"].items():
        print("relief", k, "H/L", round(m["heavy_uses"]["mean"], 1), round(m["light_uses"]["mean"], 1),
              "lateH/L", round(m["heavy_late"]["mean"], 1), round(m["light_late"]["mean"], 1),
              "E/T/lowE/crash", round(m["energy"]["mean"], 2), round(m["tension"]["mean"], 2), round(m["low_energy_steps"]["mean"], 2), round(m["crashes"]["mean"] * len(out["seeds"]), 1))


if __name__ == "__main__":
    main()
