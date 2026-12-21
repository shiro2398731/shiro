"""Fresh 100-seed validation of harm-guard boundary (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import harm_guard_boundary  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_harm_guard_boundary_validation.json"


def run_harm_guard_boundary_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    b = harm_guard_boundary(seeds=seeds)
    return {"note": "Fresh seeds 1000-1099; isolated grounded-action toy p_harm=.45; post-harm brake / both guards (post_care30+post_harm30) vs none across danger/initial fear/initial energy; no live P2/LLM.",
            "seeds": seeds, "boundary": b}


def main():
    out = run_harm_guard_boundary_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for section, cells in out["boundary"].items():
        for key, g in cells.items():
            print(section, key, "nocare harms", round(g["nocare_none"]["mean_harms"], 2),
                  "harm30", round(g["nocare_harm30"]["mean_harms"], 2),
                  "hard both", round(g["hard_both30"]["mean_harms"], 2),
                  "g3 both", round(g["g3_both30"]["mean_harms"], 2),
                  "nov low/hard both", round(g["nocare_harm30"]["mean_novelty"], 2),
                  round(g["hard_both30"]["mean_novelty"], 2),
                  "highF hard/g3 both", round(g["hard_both30"]["mean_high_fear_steps"], 2),
                  round(g["g3_both30"]["mean_high_fear_steps"], 2))


if __name__ == "__main__":
    main()
