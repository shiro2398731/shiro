"""Stage II S2-13: shadow coupling of candidate choice to real live body quantities (read-only)."""
from __future__ import annotations

import json
import pathlib
import pickle
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import (  # noqa: E402
    BodyState, GrowthNeed, choose_option, make_options,
)

OUT = ROOT / "data/experiments/stage_ii_real_state_shadow_results.json"


def main():
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(ROOT / "data/state/l5.pkl", tmp)
    d = pickle.loads(tmp.read_bytes())
    energy = float(d.get("energy", 0.5))
    growth_level = float((d.get("growth") or {}).get("level", 0.0))
    hist = [float(x) for x in (d.get("tension_history") or [])][-64:]
    tension = hist[-1] if hist else float((d.get("drive") or {}).get("sum", 0.0))
    med = sorted(hist)[len(hist) // 2] if hist else None
    def choose(en, gl, t=None, h=None, policy="homeostatic"):
        st = BodyState(energy=en, tension=tension if t is None else t,
                       tension_history=hist if h is None else h,
                       growth=GrowthNeed(level=growth_level if gl is None else gl))
        opt = choose_option(st, make_options(), policy=policy)
        return opt.key
    scenarios = []
    scenarios.append({"name": "real_current", "energy": energy, "growth_level": growth_level,
                      "tension": tension, "tension_median": med,
                      "choice": choose(energy, growth_level)})
    scenarios.append({"name": "real_state_but_high_growth_0.8", "choice": choose(energy, 0.8)})
    scenarios.append({"name": "real_state_but_low_energy_0.08_high_growth0.8",
                      "choice": choose(0.08, 0.8)})
    scenarios.append({"name": "real_state_low_energy0.08_low_growth",
                      "choice": choose(0.08, growth_level)})
    scenarios.append({"name": "real_state_low_growth0.1_safeEnergy", "choice": choose(0.5, 0.1)})
    scenarios.append({"name": "counterfactual_below_median_tension_high_growth_safe_energy",
                      "energy": 0.5, "growth_level": 0.8, "tension": (med - 100.0 if med is not None else 0.0),
                      "choice": choose(0.5, 0.8, t=(med - 100.0 if med is not None else 0.0))})
    out = {"note": "Shadow projection only: candidate choice from read-only live body numbers; no live P2 change, no words/LLM.",
           "real": {"energy": energy, "growth_level": growth_level, "tension": tension,
                    "tension_history_median": med, "tension_history_n": len(hist),
                    "current_growth_threshold_used": 0.6, "energy_floor": 0.05, "margin": 0.05},
           "scenarios": scenarios}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
