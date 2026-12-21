"""Fresh 100-seed validation of the post-care protection-window boundary (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import post_care_protection_boundary  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_protection_boundary_validation.json"


def run_protection_boundary_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    b = post_care_protection_boundary(seeds=seeds)
    return {"note": "Fresh seeds 1000-1099; isolated grounded-action toy; post-care protection window k=0/30 hard severe .8 / soft gain3 vs no-care across danger, initial fear, initial energy; no live P2/LLM.",
            "seeds": seeds, "boundary": b}


def main():
    out = run_protection_boundary_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for section, groups in out["boundary"].items():
        for key, g in groups.items():
            n = g["nocare"]
            print(section, key, "nocare harms", round(n["mean_harms"], 2),
                  "hard30", round(g["hard"]["30"]["mean_harms"], 2),
                  "g3_30", round(g["soft_g3"]["30"]["mean_harms"], 2),
                  "nov nocare/hard30/g3_30", round(n["mean_novelty"], 2),
                  round(g["hard"]["30"]["mean_novelty"], 2), round(g["soft_g3"]["30"]["mean_novelty"], 2),
                  "rests", round(n["mean_rests"], 1), round(g["hard"]["30"]["mean_rests"], 1),
                  "explores", round(n["mean_explores"], 1), round(g["hard"]["30"]["mean_explores"], 1))


if __name__ == "__main__":
    main()
