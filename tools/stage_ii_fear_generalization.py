"""Stage II S2-22: similarity generalization of fear from a single injury."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_fear_generalization  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_fear_generalization_results.json"


def main():
    out = {"note": "Toy S2-22: one injury at A=(0,0), B=(1,0) safe; RBF vs exact fear. NOT live P2.", "rows": []}
    out["rows"].append(simulate_fear_generalization("exact"))
    for sigma in (0.1, 0.25, 0.5, 1.0, 1.5):
        out["rows"].append(simulate_fear_generalization("kernel", sigma=sigma))
    for r in out["rows"]:
        print("mode", r["mode"], "sigma", r["sigma"])
        for row in r["rows"]:
            print(" ", row["probe"], "fear", round(row["fear"], 3), "avoid", row["avoid"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
