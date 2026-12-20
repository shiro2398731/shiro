"""Stage II S2-23: safe exposure at a similar-but-safe context extinguishes generalized fear."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_fear_extinction  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_fear_extinction_results.json"


def main():
    out = {"note": "Toy S2-23; A remains dangerous, only near_A gets safe exposures; NOT live P2.", "rows": []}
    for k in (0, 1, 2, 5, 10, 20):
        r = {"exposures": k, "points": simulate_fear_extinction(k)["points"]}
        out["rows"].append(r)
        print("k", k, {n: (round(p["fear"], 3), p["avoid"]) for n, p in r["points"].items()})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
