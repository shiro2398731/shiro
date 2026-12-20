"""Stage II S2-14: shadow long-run from real live body numbers (read-only)."""
from __future__ import annotations

import json
import pathlib
import pickle
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import simulate_shadow_longrun  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_shadow_longrun_results.json"


def main():
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(ROOT / "data/state/l5.pkl", tmp)
    d = pickle.loads(tmp.read_bytes())
    energy = float(d.get("energy", 0.5))
    growth = float((d.get("growth") or {}).get("level", 0.0))
    hist = [float(x) for x in (d.get("tension_history") or [])][-64:]
    med = sorted(hist)[len(hist) // 2] if hist else 1.0
    med = med if med > 0 else 1.0
    hist_norm = [x / med for x in hist] if hist else [1.0] * 8
    cur_norm = hist_norm[-1] if hist_norm else 1.0
    out = {"note": "Shadow long-run toy candidate from real-like initial numbers; NOT live P2; no words/LLM.",
           "real_snapshot": {"energy": energy, "growth_level": growth,
                             "tension_median_raw": med, "tension_current_norm": cur_norm,
                             "tension_history_norm_head": hist_norm[:3]},
           "runs": []}
    runs = [("real_initial", energy, growth, cur_norm, hist_norm),
            ("real_but_growth_0.8", energy, 0.8, cur_norm, hist_norm),
            ("real_but_energy_0.5_growth_0.8_tension_below", 0.5, 0.8, 0.95, [1.0] * 8),
            ("real_but_energy_0.08", 0.08, growth, cur_norm, hist_norm)]
    for name, e, g, t, h in runs:
        r = simulate_shadow_longrun(e, g, t, h, steps=480, seed=0)
        r["scenario"] = name
        out["runs"].append(r)
        print(json.dumps(r, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
