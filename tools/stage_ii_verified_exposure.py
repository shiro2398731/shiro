"""Stage II S2-24: narrow exposure kernel spares true danger while extinguishing near-safe fear."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_fear_extinction  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_verified_exposure_results.json"


def main():
    out = {"note": "Toy S2-24: fear injury kernel sigma=.25; exposure extinction kernel sigma_exp varied; NOT live P2.",
           "rows": []}
    for s_exp in (0.02, 0.05, 0.1, 0.25):
        for k in (0, 2, 5, 20):
            r = simulate_fear_extinction(k, sigma=0.25, sigma_exposure=s_exp)
            row = {"sigma_exposure": s_exp, "exposures": k,
                   "near_A_fear": r["points"]["near_A_exposure"]["fear"],
                   "near_A_avoid": r["points"]["near_A_exposure"]["avoid"],
                   "A_fear": r["points"]["A_actual_injury"]["fear"],
                   "A_avoid": r["points"]["A_actual_injury"]["avoid"]}
            out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
