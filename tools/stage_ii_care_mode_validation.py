"""Fresh 100-seed validation of grounded-action care modes (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import summarize_grounded_loop  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_care_mode_validation.json"
CONFIGS = {
    "default_care0": {},
    "fear070_care0": {"initial_fear": 0.70},
    "fear070_care080_distress_first": {"initial_fear": 0.70, "initial_care_available": 0.80},
    "fear070_care080_tension_only_after_safety": {
        "initial_fear": 0.70, "initial_care_available": 0.80, "care_mode": "tension_only_after_safety"},
    "default_care080_distress_first": {"initial_care_available": 0.80},
    "default_care080_tension_only_after_safety": {
        "initial_care_available": 0.80, "care_mode": "tension_only_after_safety"},
    "tension085_care080_tension_only_after_safety": {
        "initial_tension": 0.85, "initial_care_available": 0.80, "care_mode": "tension_only_after_safety"},
}


def run_care_mode_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    return {"note": "Fresh seeds 1000-1099; isolated constructed grounded-action toy, p_harm=.45; no live P2/LLM.",
            "seeds": seeds,
            "configs": {name: summarize_grounded_loop(seeds=seeds, **kw) for name, kw in CONFIGS.items()}}


def main():
    out = run_care_mode_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for name, d in out["configs"].items():
        print(name, "nov", round(d["mean_novelty"], 3), "harms", round(d["mean_harms"], 2),
              "highF", round(d["mean_high_fear_steps"], 2), "unmet", round(d["mean_unmet"], 3),
              "rests", round(d["mean_rests"], 2), "cares", round(d["mean_cares"], 2),
              "safe", round(d["mean_safe_probes"], 2), "explores", round(d["mean_explores"], 2),
              "avoids", round(d["mean_avoids"], 2), "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
