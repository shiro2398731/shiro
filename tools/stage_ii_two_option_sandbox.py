"""Stage II S2-2: run the isolated no-language two-option homeostatic sandbox."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import run_episode  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_two_option_sandbox_results.json"


def main():
    out = {"note": "Toy candidate policy on opaque A/B options; NOT live P2 evidence; no words/LLM used by policy.",
           "seeds": 20, "episodes": []}
    for policy in ("homeostatic", "always_safe", "always_novel", "random"):
        rows = [run_episode(policy, 240, seed) for seed in range(20)]
        summary = {"policy": policy,
                   "novelty_choices_mean": sum(r["novelty_choices"] for r in rows) / len(rows),
                   "safe_choices_mean": sum(r["safe_choices"] for r in rows) / len(rows),
                   "low_energy_steps_mean": sum(r["low_energy_steps"] for r in rows) / len(rows),
                   "mean_energy_mean": sum(r["mean_energy"] for r in rows) / len(rows),
                   "min_energy_min": min(r["min_energy"] for r in rows),
                   "mean_tension_mean": sum(r["mean_tension"] for r in rows) / len(rows),
                   "final_energy_mean": sum(r["final_energy"] for r in rows) / len(rows),
                   "mean_growth_mean": sum(r["mean_growth"] for r in rows) / len(rows)}
        out["episodes"].append(summary)
        print(json.dumps(summary, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
