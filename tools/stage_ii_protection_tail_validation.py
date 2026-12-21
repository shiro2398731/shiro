"""Fresh 100-seed validation of protection-window tail risk (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import protection_window_tail_risk  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_protection_tail_validation.json"


def run_protection_tail_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    t = protection_window_tail_risk(seeds=seeds)
    return {"note": "Fresh seeds 1000-1099; isolated grounded-action toy F=.70 p_harm=.45; per-seed median/p90/min/max for nocare/hard k0/k30/g3 k0/k30/g1 k30; no live P2/LLM.",
            "seeds": seeds, "tail": t}


def main():
    out = run_protection_tail_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for nm, row in out["tail"].items():
        print("\n" + nm)
        for key in ("harms", "high_fear_steps", "unmet_integral", "novelty", "cares", "safe_probes"):
            d = row[key]
            print(key, "mean", round(d["mean"], 2), "median", round(d["median"], 2),
                  "p90", round(d["p90"], 2), "min", round(d["min"], 2), "max", round(d["max"], 2))


if __name__ == "__main__":
    main()
