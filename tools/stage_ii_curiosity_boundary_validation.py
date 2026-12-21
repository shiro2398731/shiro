"""Fresh 100-seed validation of pure curiosity-probe boundaries (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.integrated_safety_exploration_research import pure_curiosity_boundary_comparison  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_curiosity_boundary_validation.json"


def run_curiosity_boundary_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    c = pure_curiosity_boundary_comparison(seeds=seeds)
    return {"note": "Fresh seeds 1000-1099; isolated integrated safety/fatigue toy; danger safe=.02; switch .02<->.30 at step200; no live P2/LLM.",
            "seeds": seeds, "danger": c["danger"], "switch": c["switch"]}


def main():
    out = run_curiosity_boundary_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for sec in ("danger", "switch"):
        for case, row in out[sec].items():
            print(sec, case)
            for name, d in row.items():
                print(" ", name, "nov", round(d["mean_novelty_total"], 3),
                      "highF", round(d["mean_high_fear_steps"], 2), "harms", round(d["mean_harms"], 2),
                      "unmet", round(d["mean_unmet_integral"], 3), "lowE", round(d["mean_low_energy_steps"], 2),
                      "lateNov", round(d["mean_late_novelty_total"], 3), "lateHarms", round(d["mean_late_harms"], 2),
                      "lateSafe", round(d["mean_late_safe_explores"], 2), "safe", round(d["mean_safe_explores"], 2),
                      "risky", round(d["mean_risky_explores"], 2), "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
