"""Stage II S2-1: no-language homeostatic choice probe using real Stream/ActionGate/GrowthNeed."""
from __future__ import annotations

import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.action import ActionGate, HOLD, LEAVE, RECALL  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_no_language_choice_results.json"


class DummyDrive:
    def __init__(self, tension): self.tension = float(tension)
    def summary(self): return {"sum": self.tension}


def probe_stream(tension, history, energy, growth_level, growth_threshold=0.6,
                 growth_margin=0.05, energy_floor=0.05, use_growth=True):
    st = Stream(dim=8)
    st.drive = DummyDrive(tension)
    st._tension_history = collections.deque([float(x) for x in history], maxlen=64)
    st.use_growth_drive = bool(use_growth)
    st.growth_threshold = float(growth_threshold)
    st.growth_margin = float(growth_margin)
    st.metabolism_floor = float(energy_floor)
    st.energy = float(energy)
    st.growth.level = float(growth_level)
    st.use_action_values = False
    st.use_recall_valuation = False
    st.use_self_valuation = False
    st.force_action = None
    st._memory_action_values = None
    st._memory_expected = None
    st._memory_preferred_action = None
    st._memory_prior_action = None
    st._memory_avoid_action = None
    a = int(st._choose_action())
    return {"tension": tension, "history": list(history), "energy": energy,
            "growth_level": growth_level, "growth_threshold": growth_threshold,
            "energy_floor": energy_floor, "growth_margin": growth_margin,
            "action": {HOLD: "HOLD", LEAVE: "LEAVE", RECALL: "RECALL"}.get(a, str(a))}


def main():
    gate = ActionGate()
    out = {"action_gate": [], "stream_choice": [], "sources": "real Stream/ActionGate/GrowthNeed; no words/LLM; temp instances"}
    for past, cur in (([], 50.0), ([10, 12, 14, 16], 12.0), ([10, 12, 14, 16], 20.0)):
        a = gate.choose(cur, past)
        out["action_gate"].append({"past": past, "current": cur,
                                   "action": {HOLD: "HOLD", LEAVE: "LEAVE"}.get(int(a), str(a))})
    scenarios = [
        ("low_tension_low_growth", 5.0, [10, 12, 14, 16], 0.5, 0.2),
        ("high_tension_low_growth", 20.0, [10, 12, 14, 16], 0.5, 0.2),
        ("high_growth_safe_energy", 5.0, [10, 12, 14, 16], 0.5, 0.8),
        ("high_growth_low_energy", 5.0, [10, 12, 14, 16], 0.08, 0.8),
        ("high_growth_exact_margin", 5.0, [10, 12, 14, 16], 0.10, 0.8),
        ("high_growth_below_threshold", 5.0, [10, 12, 14, 16], 0.5, 0.4),
    ]
    for name, t, hist, e, g in scenarios:
        r = probe_stream(t, hist, e, g); r["scenario"] = name
        out["stream_choice"].append(r)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
