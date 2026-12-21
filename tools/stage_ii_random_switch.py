"""Random-switch long-horizon validation for relief-efficiency policies (toy only)."""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.relief_efficiency_research import simulate_random_switch  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_random_switch_validation.json"
POLICIES = {
    "learn": {},
    "learn_window": dict(explore_prob=0.12, window_k=3),
    "learn_window_stale": dict(explore_prob=0.12, window_k=3, staleness_weight=0.15),
}


def run_random_switch(seeds=range(20), steps: int = 2000) -> dict:
    out = {"note": "Random alternating A/B blocks 40-100 steps; 2000 steps; toy only/no LLM.", "seeds": list(seeds), "steps": steps}
    for name, kw in POLICIES.items():
        rows = [simulate_random_switch(name, seed=s, steps=steps, **kw) for s in seeds]
        states = [r for r, q in rows]
        qs = [q for r, q in rows]
        out[name] = {
            "mean_mismatch_rate": statistics.fmean(q["mismatch_rate"] for q in qs),
            "mean_reliefs_after_burn": statistics.fmean(q["reliefs_after_burn"] for q in qs),
            "mean_energy": statistics.fmean(r.energy for r in states),
            "mean_tension": statistics.fmean(r.tension for r in states),
            "mean_low_energy_steps": statistics.fmean(r.low_energy_steps for r in states),
            "mean_high_tension_steps": statistics.fmean(r.high_tension_steps for r in states),
            "mean_unmet_integral": statistics.fmean(r.unmet_integral for r in states),
            "total_crashes": sum(r.crashes for r in states),
            "mean_reliefs": statistics.fmean(r.reliefs for r in states),
            "mean_heavy_uses": statistics.fmean(r.heavy_uses for r in states),
            "mean_light_uses": statistics.fmean(r.light_uses for r in states),
        }
    return out


def main():
    out = run_random_switch()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for name in POLICIES:
        d = out[name]
        print(name, {k: round(d[k], 3) if isinstance(d[k], float) else d[k] for k in
                     ("mean_mismatch_rate", "mean_reliefs_after_burn", "mean_energy", "mean_tension",
                      "mean_low_energy_steps", "total_crashes", "mean_heavy_uses", "mean_light_uses")})


if __name__ == "__main__":
    main()
