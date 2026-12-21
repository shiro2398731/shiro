"""Fresh 100-seed validation for isolated secure-base care x exploration toy."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.secure_base_exploration_research import summarize_secure_base  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_secure_base_validation.json"
CASES = {
    "reliable": dict(p_care=0.85),
    "unreliable": dict(p_care=0.15),
    "down_85_to_15": dict(p_care=0.85, switch_to=0.15),
    "up_15_to_85": dict(p_care=0.15, switch_to=0.85),
}
POLICIES = {
    "no_care": ("no_care", {}),
    "always_seek": ("always_seek", {}),
    "trust_window": ("trust_window", {"window_k": 4}),
    "window_2": ("trust_window", {"window_k": 2}),
    "dual_t2": ("trust_dual", {"window_k": 4}),
}


def run_secure_validation(seeds=range(1000, 1100), steps=400) -> dict:
    seeds = list(seeds)
    out = {"note": "Fresh seeds 1000-1099; isolated secure-base toy; no live P2/LLM.",
           "seeds": seeds, "steps": steps, "cases": {}}
    for case, kw in CASES.items():
        out["cases"][case] = {name: summarize_secure_base(pol, seeds=seeds, steps=steps, **extra, **kw)
                              for name, (pol, extra) in POLICIES.items()}
    return out


def main():
    out = run_secure_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for case, row in out["cases"].items():
        print(case)
        for p in POLICIES:
            d = row[p]
            print(" ", p, "E", round(d["mean_energy"], 3), "F", round(d["mean_fear"], 3),
                  "lowE", round(d["mean_low_energy_steps"], 2), "highF", round(d["mean_high_fear_steps"], 2),
                  "unmet", round(d["mean_unmet_integral"], 3), "novelty", round(d["mean_novelty_total"], 3),
                  "explores", round(d["mean_explores"], 2), "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
