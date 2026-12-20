"""Stage II S2-3: toy safety-cue conditioning and separation response."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_separation, SafetyCueLearner  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_attachment_sandbox_results.json"


def main():
    out = {"note": "Toy safety conditioning candidate; NOT evidence of live P2 attachment/love; no words/LLM.",
           "learner": None, "separation": []}
    l = SafetyCueLearner(("A", "B"), alpha=0.25)
    for _ in range(48):
        l.observe("A", 1.0); l.observe("B", 0.0)
    out["learner"] = {"cube_values_after_48": l.value, "preferred": l.prefer(("A", "B"))}
    for pretrain in (False, True):
        for absent in (False, True):
            rows = [simulate_separation(pretrain, absent, steps=60) for _ in range(20)]
            def mean(k): return sum(r[k] for r in rows) / len(rows)
            s = {"pretrain": pretrain, "absent": absent,
                 "caregiver_value_mean": mean("caregiver_value"),
                 "approach_A_steps_mean": mean("approach_A_steps"),
                 "mean_tension_mean": mean("mean_tension"),
                 "first_half_tension_mean": mean("first_half_tension"),
                 "final_tension_mean": mean("final_tension")}
            out["separation"].append(s)
            print(json.dumps(s, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
