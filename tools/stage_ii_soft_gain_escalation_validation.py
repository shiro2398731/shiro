"""Fresh 100-seed validation of soft-gain escalation partial tail rescue (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import soft_gain_escalation  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_soft_gain_escalation_validation.json"


def run_soft_gain_escalation_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    s = soft_gain_escalation(seeds=seeds)
    return {"note": "Fresh seeds 1000-1099; isolated grounded-action toy F=.10/.50/.70/.90 k30, E=.15 F=.70 k30, F=.50/.70/.90 k60; hard/g3/g5/g8 with post-care30; no live P2/LLM.",
            "seeds": seeds, "contexts": s}


def main():
    out = run_soft_gain_escalation_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for ctx, modes in out["contexts"].items():
        print("\n" + ctx)
        for nm, d in modes.items():
            print(nm, "harms", round(d["mean_harms"], 2), "highF", round(d["mean_high_fear_steps"], 2),
                  round(d["high_fear_median"], 1), round(d["high_fear_p90"], 1), round(d["high_fear_max"], 1),
                  "unmet", round(d["mean_unmet"], 3), "nov", round(d["mean_novelty"], 2),
                  "cares", round(d["mean_cares"], 2), "rests", round(d["mean_rests"], 1),
                  "safe", round(d["mean_safe_probes"], 1), "explores", round(d["mean_explores"], 2),
                  "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
