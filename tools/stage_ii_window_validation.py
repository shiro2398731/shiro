"""Fresh 100-seed validation of trust-window size tradeoff in secure-base toy."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.secure_base_exploration_research import window_size_case_sweep  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_window_fresh100.json"


def run_window_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    sweep = window_size_case_sweep(seeds=seeds)
    return {"note": "Fresh seeds 1000-1099; isolated secure-base toy, epsilon=.05; no live P2/LLM.",
            "seeds": seeds, "windows": {str(k): v for k, v in sweep.items()}}


def main():
    out = run_window_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for k, row in out["windows"].items():
        print("K", k)
        for case, d in row.items():
            print(" ", case, "lowE", round(d["mean_low_energy_steps"], 2),
                  "highF", round(d["mean_high_fear_steps"], 2),
                  "unmet", round(d["mean_unmet_integral"], 3),
                  "self", round(d["mean_self_soothes"], 2),
                  "novelty", round(d["mean_novelty_total"], 3),
                  "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
