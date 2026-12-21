"""Fresh 100-seed validation of post-harm guard / post-care guard combinations (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import harm_guard_comparison  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_harm_guard_validation.json"


def run_harm_guard_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    c = harm_guard_comparison(seeds=seeds)
    return {"note": "Fresh seeds 1000-1099; isolated grounded-action toy p_harm=.45, initial fear .10/.70; nocare/hard severe .8/soft gain3 x none/postharm30/postcare30/both30; no live P2/LLM.",
            "seeds": seeds, "configs": c}


def main():
    out = run_harm_guard_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for f, modes in out["configs"].items():
        for m, guards in modes.items():
            for g, d in guards.items():
                print("F", f, m, g, "harms", round(d["mean_harms"], 2),
                      "highF", round(d["mean_high_fear_steps"], 2),
                      "nov", round(d["mean_novelty"], 2),
                      "rests", round(d["mean_rests"], 1),
                      "explores", round(d["mean_explores"], 1),
                      "safe", round(d["mean_safe_probes"], 1),
                      "cares", round(d["mean_cares"], 1))


if __name__ == "__main__":
    main()
