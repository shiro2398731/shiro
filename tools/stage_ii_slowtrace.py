"""Stage II S2-8: slow latent safety trace speeds reacquisition without slowing extinction."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import (  # noqa: E402
    reacquisition_trials_dual, reacquisition_trials_fast,
)

OUT = ROOT / "data/experiments/stage_ii_slowtrace_results.json"


def main():
    out = {"note": "Toy S2-8 dual-trace; candidate only, NOT live P2.",
           "extinction_trials": [], "sensitivity": []}
    for n in (0, 20, 60, 120):
        f = reacquisition_trials_fast(n); d = reacquisition_trials_dual(n)
        row = {"extinct_trials": n,
               "fast_only_safety_after_extinction": f["safety_after_extinction"],
               "fast_only_reacquire_trials": f["reacquire_trials_to_target"],
               "dual_fast_after_extinction": d["fast_after_extinction"],
               "dual_slow_after_extinction": d["slow_after_extinction"],
               "dual_reacquire_trials": d["reacquire_trials_to_target"]}
        out["extinction_trials"].append(row); print(json.dumps(row, ensure_ascii=False))
    for boost in (0.0, 1.0, 2.0, 4.0):
        for aslow in (0.001, 0.005, 0.02):
            d = reacquisition_trials_dual(60, 0.05, aslow, boost)
            row = {"boost": boost, "alpha_slow": aslow,
                   "slow_after_extinction": d["slow_after_extinction"],
                   "reacquire_trials": d["reacquire_trials_to_target"]}
            out["sensitivity"].append(row)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
