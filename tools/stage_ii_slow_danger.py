"""Stage II S2-10: slow safety trace can keep approaching a now-harmful cue."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_slow_danger_tradeoff  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_slow_danger_results.json"


def main():
    out = {"note": "Toy S2-10: safe cue later becomes harmful; B=clip(fast+w*slow); NOT live P2.", "rows": []}
    for w in (0.0, 0.25, 0.5, 0.75, 1.0):
        r = simulate_slow_danger_tradeoff(w, 120)
        out["rows"].append(r); print(json.dumps(r, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
