"""Fresh 100-seed validation of soft severe care across low/high danger (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import severe_soft_danger_sweep  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_severe_soft_danger_validation.json"


def run_severe_soft_danger_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    sw = severe_soft_danger_sweep(seeds=seeds, p_harms=(0.20, 0.70))
    return {"note": "Fresh seeds 1000-1099; isolated grounded-action toy; soft severe gain1/gain3 vs hard severe .8 vs nocare at low/high danger, default and F.70 starts; no live P2/LLM.",
            "seeds": seeds, "danger": sw}


def main():
    out = run_severe_soft_danger_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for ph, row in out["danger"].items():
        for label in ("default", "initial_fear_070"):
            for name, d in row[label].items():
                print("ph", ph, label, name, "nov", round(d["mean_novelty"], 3),
                      "harms", round(d["mean_harms"], 2), "highF", round(d["mean_high_fear_steps"], 2),
                      "unmet", round(d["mean_unmet"], 3), "rests", round(d["mean_rests"], 2),
                      "cares", round(d["mean_cares"], 2), "safe", round(d["mean_safe_probes"], 2),
                      "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
