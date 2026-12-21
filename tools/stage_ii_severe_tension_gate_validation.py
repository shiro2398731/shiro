"""Fresh 100-seed validation of severe/soft tension-gate behavior (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import severe_care_tension_gate_comparison  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_severe_tension_gate_validation.json"


def run_severe_tension_gate_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    sw = severe_care_tension_gate_comparison(seeds=seeds)
    return {"note": "Fresh seeds 1000-1099; isolated grounded-action toy p_harm=.45 initial tension .90, initial fear .10/.40/.70; hard/soft g3 with tension gate .85 vs fear-only (tension threshold 2.0) vs nocare; no live P2/LLM.",
            "seeds": seeds, "fear": sw}


def main():
    out = run_severe_tension_gate_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for f, row in out["fear"].items():
        for name, d in row.items():
            print("F", f, name, "nov", round(d["mean_novelty"], 3), "harms", round(d["mean_harms"], 2),
                  "highF", round(d["mean_high_fear_steps"], 2), "unmet", round(d["mean_unmet"], 3),
                  "rests", round(d["mean_rests"], 2), "cares", round(d["mean_cares"], 2),
                  "safe", round(d["mean_safe_probes"], 2), "finalT", round(d["mean_final_tension"], 3),
                  "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
