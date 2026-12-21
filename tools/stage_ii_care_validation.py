"""Fresh 100-seed validation for care-seeking trust memory policies (toy only)."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.care_seeking_research import simulate_care_seeking  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_care_validation.json"
CASES = {
    "reliable": dict(p_care=0.85),
    "unreliable": dict(p_care=0.15),
    "down_85_to_15": dict(p_care=0.85, switch_to=0.15),
    "up_15_to_85": dict(p_care=0.15, switch_to=0.85),
}
POLICIES = {
    "all_history": ("trust", {}),
    "window_2": ("trust_window", {"trust_window_k": 2}),
    "window_4": ("trust_window", {"trust_window_k": 4}),
    "window_8": ("trust_window", {"trust_window_k": 8}),
    "dual_4_t2": ("trust_dual", {"trust_window_k": 4, "dual_success_threshold": 2}),
    "dual_4_t3": ("trust_dual", {"trust_window_k": 4, "dual_success_threshold": 3}),
    "dual_3_t2": ("trust_dual", {"trust_window_k": 3, "dual_success_threshold": 2}),
    "always_self": ("always_self", {}),
    "always_seek": ("always_seek", {}),
}


def _summarize(policy, extra, seeds, case_kw, steps=400):
    runs = [simulate_care_seeking(policy, seed=s, steps=steps, **extra, **case_kw) for s in seeds]
    return {
        "mean_fear": statistics.fmean(r.fear for r in runs),
        "mean_low_energy_steps": statistics.fmean(r.low_energy_steps for r in runs),
        "total_crashes": sum(r.crashes for r in runs),
        "mean_high_fear_steps": statistics.fmean(r.high_fear_steps for r in runs),
        "mean_unmet_integral": statistics.fmean(r.unmet_integral for r in runs),
        "mean_seeks": statistics.fmean(r.seeks for r in runs),
        "mean_self_soothes": statistics.fmean(r.self_soothes for r in runs),
        "mean_care_successes": statistics.fmean(r.care_successes for r in runs),
    }


def run_care_validation(seeds=range(1000, 1100), steps=400) -> dict:
    seeds = list(seeds)
    out = {"note": "Fresh seeds 1000-1099; isolated care-trust toy only; no live P2/LLM.",
           "seeds": seeds, "steps": steps, "cases": {}}
    for case, kw in CASES.items():
        out["cases"][case] = {name: _summarize(pol, extra, seeds, kw, steps)
                              for name, (pol, extra) in POLICIES.items()}
    return out


def main():
    out = run_care_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for case, row in out["cases"].items():
        print(case)
        for name in ("all_history", "window_2", "window_4", "window_8", "dual_4_t2", "dual_4_t3", "dual_3_t2", "always_self", "always_seek"):
            d = row[name]
            print(" ", name, "F", round(d["mean_fear"], 3), "lowE", round(d["mean_low_energy_steps"], 2),
                  "highF", round(d["mean_high_fear_steps"], 2), "unmet", round(d["mean_unmet_integral"], 3),
                  "seeks", round(d["mean_seeks"], 2), "self", round(d["mean_self_soothes"], 2),
                  "succ", round(d["mean_care_successes"], 2), "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
