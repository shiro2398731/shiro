"""Stage II S2-25: evidence-gated extinction — only directly verified-safe contexts lose fear."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_verified_exposure  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_evidence_extinction_results.json"


def main():
    out = {"note": "Toy S2-25: only direct safe observations reduce fear at that context; NOT live P2.",
           "rows": []}
    for near_n in (0, 2, 5, 20):
        for a_n in (0, 5):
            r = simulate_verified_exposure(safe_exposures_near_A=near_n,
                                           safe_exposures_A=a_n)
            row = {"near_A_exposures": near_n, "A_exposures": a_n,
                   "near_A_fear": r["points"]["near_A"]["fear"],
                   "near_A_avoid": r["points"]["near_A"]["avoid"],
                   "A_fear": r["points"]["A"]["fear"],
                   "A_avoid": r["points"]["A"]["avoid"]}
            out["rows"].append(row); print(json.dumps(row, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
