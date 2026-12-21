"""Fresh 100-seed validation of severe/soft care under initial fatigue (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import severe_care_energy_sweep  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_severe_care_energy_validation.json"


def run_severe_care_energy_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    sw = severe_care_energy_sweep(seeds=seeds)
    return {"note": "Fresh seeds 1000-1099; isolated grounded-action toy p_harm=.45, initial F=.70, initial energy .15/.30/.50/.80; hard severe .8 vs soft gain1/gain3 vs nocare; no live P2/LLM.",
            "seeds": seeds, "energy": sw}


def main():
    out = run_severe_care_energy_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for e, group in out["energy"].items():
        for name, d in group.items():
            print("E", e, name, "nov", round(d["mean_novelty"], 3), "harms", round(d["mean_harms"], 2),
                  "highF", round(d["mean_high_fear_steps"], 2), "unmet", round(d["mean_unmet"], 3),
                  "rests", round(d["mean_rests"], 2), "cares", round(d["mean_cares"], 2),
                  "safe", round(d["mean_safe_probes"], 2), "lowE", round(d["mean_low_energy_steps"], 2),
                  "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
