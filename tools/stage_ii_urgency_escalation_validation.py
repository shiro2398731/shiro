"""Fresh 100-seed validation of missed-care urgency escalation (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import urgency_escalation_sweep  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_urgency_escalation_validation.json"


def run_urgency_escalation_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    s = urgency_escalation_sweep(seeds=seeds)
    return {"note": "Fresh seeds 1000-1099; isolated grounded-action toy postcare30+harm30; severe_soft_escalation 0/.25/.5/1/2 for g3/g5 x care.8/1.0 at F=.90/.70/.50/.10 and E=.15 F=.70; no live P2/LLM.",
            "seeds": seeds, "contexts": s}


def main():
    out = run_urgency_escalation_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for ctx, modes in out["contexts"].items():
        print("\n" + ctx)
        for nm, rows in modes.items():
            for esc, d in rows.items():
                print(nm, "esc", esc, "harms", round(d["mean_harms"], 2),
                      "highF", round(d["mean_high_fear_steps"], 2),
                      round(d["high_fear_median"], 1), round(d["high_fear_p90"], 1), round(d["high_fear_max"], 1),
                      "unmet", round(d["mean_unmet"], 3), "nov", round(d["mean_novelty"], 2),
                      "cares", round(d["mean_cares"], 2), "rests", round(d["mean_rests"], 1),
                      "safe", round(d["mean_safe_probes"], 1), "explores", round(d["mean_explores"], 2),
                      "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
