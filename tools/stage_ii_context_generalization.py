"""Stage II S2-12: similarity generalization of safety across context vectors."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_context_generalization  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_context_generalization_results.json"


def main():
    out = {"note": "Toy S2-12; 2D numeric contexts, RBF kernel vs exact table; NOT live P2.", "sigmas": []}
    for sigma in (0.1, 0.25, 0.5, 1.0):
        r = simulate_context_generalization(sigma)
        out["sigmas"].append(r)
        print("sigma", sigma)
        for row in r["rows"]:
            print(" ", row["probe"], "kernel", round(row["kernel_prediction"], 3),
                  "table", row["table_prediction"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
