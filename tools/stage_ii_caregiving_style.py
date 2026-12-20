"""Stage II S2-4: unpredictable caregiving -> safety learning / secure-base exploration toy."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_caregiving_style  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_caregiving_style_results.json"


def mean(rows, k):
    return statistics.mean(r[k] for r in rows)


def main():
    out = {"note": "Toy S2-4 model; NOT live P2 evidence; no words/LLM.",
           "reliability": [], "sensitivity": []}
    for rel in (1.0, 0.75, 0.5, 0.25):
        rows = [simulate_caregiving_style(rel, seed=s) for s in range(20)]
        row = {"reliability": rel, "seeds": 20,
               "learned_safety_A": mean(rows, "learned_safety_A"),
               "novelty_steps": mean(rows, "novelty_steps"),
               "approach_steps": mean(rows, "approach_steps"),
               "low_energy_steps": mean(rows, "low_energy_steps"),
               "mean_tension": mean(rows, "mean_tension"),
               "final_tension": mean(rows, "final_tension")}
        out["reliability"].append(row); print(json.dumps(row, ensure_ascii=False))
    for alpha in (0.02, 0.05, 0.15, 0.3):
        for gate in (0.5, 0.75, 0.9):
            r1 = [simulate_caregiving_style(1.0, seed=s, alpha=alpha, explore_gate=gate) for s in range(5)]
            r4 = [simulate_caregiving_style(0.4, seed=s, alpha=alpha, explore_gate=gate) for s in range(5)]
            row = {"alpha": alpha, "explore_gate": gate,
                   "stable_safety": mean(r1, "learned_safety_A"),
                   "unstable_safety": mean(r4, "learned_safety_A"),
                   "stable_novelty": mean(r1, "novelty_steps"),
                   "unstable_novelty": mean(r4, "novelty_steps"),
                   "stable_tension": mean(r1, "mean_tension"),
                   "unstable_tension": mean(r4, "mean_tension")}
            out["sensitivity"].append(row)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("sensitivity rows", len(out["sensitivity"]))
    print("saved", OUT)


if __name__ == "__main__":
    main()
