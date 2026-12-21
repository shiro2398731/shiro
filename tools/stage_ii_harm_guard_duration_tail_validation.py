"""Fresh 100-seed validation of harm-guard duration tails (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import harm_guard_duration_tail  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_harm_guard_duration_tail_validation.json"
KS = (0, 20, 30, 60)


def run_harm_guard_duration_tail_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    t = harm_guard_duration_tail(seeds=seeds, ks=KS)
    return {"note": "Fresh seeds 1000-1099; isolated grounded-action toy F=.70 p_harm=.45; duration tails for post-harm k=0/20/30/60 under no-care only / hard+post-care30 / g3+post-care30; per-seed median/p90/min/max; no live P2/LLM.",
            "seeds": seeds, "tail": t}


def main():
    out = run_harm_guard_duration_tail_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for mode, rows in out["tail"].items():
        print("\n" + mode)
        for k, row in rows.items():
            print("k" + k, {key: (round(row[key]["mean"], 2), round(row[key]["median"], 2),
                                     round(row[key]["p90"], 2), round(row[key]["min"], 2),
                                     round(row[key]["max"], 2))
                            for key in ("harms", "high_fear_steps", "novelty", "cares",
                                        "safe_probes", "rests", "explores")})


if __name__ == "__main__":
    main()
