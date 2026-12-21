"""Fresh 100-seed validation of longer harm-guard duration sweep (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import harm_guard_duration_sweep  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_harm_guard_duration_validation.json"
KS = (0, 20, 25, 30, 35, 40, 60)


def run_harm_guard_duration_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    s = harm_guard_duration_sweep(seeds=seeds, ks=KS)
    return {"note": "Fresh seeds 1000-1099; isolated grounded-action toy F=.70 p_harm=.45; post-harm guard k=0/20/25/30/35/40/60, no-care-only or with post-care30+hard/g3; no live P2/LLM.",
            "seeds": seeds, "configs": s}


def main():
    out = run_harm_guard_duration_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for mode, rows in out["configs"].items():
        print("\n" + mode)
        for k, d in rows.items():
            print("k", k, "harms", round(d["mean_harms"], 2), "nov", round(d["mean_novelty"], 2),
                  "highF", round(d["mean_high_fear_steps"], 2), "rests", round(d["mean_rests"], 1),
                  "explores", round(d["mean_explores"], 2), "safe", round(d["mean_safe_probes"], 1),
                  "cares", round(d["mean_cares"], 2))


if __name__ == "__main__":
    main()
