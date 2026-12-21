"""Fresh 100-seed validation of severe-only graded care across danger levels (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import severe_graded_danger_sweep  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_severe_care_danger_validation.json"
P_HARMS = (0.20, 0.45, 0.70)


def run_severe_care_danger_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    sw = severe_graded_danger_sweep(seeds=seeds, p_harms=P_HARMS)
    return {"note": "Fresh seeds 1000-1099; isolated constructed grounded-action toy; severe_graded vs graded_probability vs nocare, default and initial fear .70; no live P2/LLM.",
            "seeds": seeds, "danger": sw}


def main():
    out = run_severe_care_danger_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for ph, row in out["danger"].items():
        for start in ("default", "initial_fear_070"):
            for name, d in row[start].items():
                print("ph", ph, start, name, "nov", round(d["mean_novelty"], 3),
                      "harms", round(d["mean_harms"], 2), "highF", round(d["mean_high_fear_steps"], 2),
                      "unmet", round(d["mean_unmet"], 3), "rests", round(d["mean_rests"], 2),
                      "cares", round(d["mean_cares"], 2), "safe", round(d["mean_safe_probes"], 2),
                      "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
