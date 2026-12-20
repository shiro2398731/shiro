"""Stage II: read-only inventory of existing non-language body signals in live P2."""
from __future__ import annotations

import json
import pathlib
import pickle
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data/experiments/stage_ii_body_inventory.json"


def main():
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(ROOT / "data/state/l5.pkl", tmp)
    d = pickle.loads(tmp.read_bytes())
    status = {}
    try:
        status = json.loads((ROOT / "data/state/dialogue_status.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    av = d.get("action_values") or {}
    layer = status.get("layer_state") or {}
    out = {
        "stream": {
            "energy": d.get("energy"), "energy_burn": d.get("energy_burn"),
            "energy_recharge": d.get("energy_recharge"),
            "fatigue_rate_state": d.get("fatigue_rate_state"),
            "rest": {k: v for k, v in (d.get("rest") or {}).items() if k in ("fatigue_rate", "sleep_pressure", "last_sleep_step")},
            "growth": d.get("growth"), "growth_threshold": d.get("growth_threshold"),
            "growth_seen_count": len(d.get("growth_seen") or []),
            "focus": d.get("focus"), "asleep": d.get("asleep"),
            "last_surprise": d.get("last_surprise"),
            "global_scale": d.get("global_scale"), "self_gain": d.get("self_gain"),
            "step_count": d.get("step_count"), "total_steps": d.get("total_steps"),
            "dwell": d.get("dwell"), "dwell_region": d.get("dwell_region"),
            "action_counts": {str(k): v for k, v in (d.get("action_counts") or {}).items()},
            "action_values": av,
            "recent_actions": list(d.get("recent_actions") or []),
            "tension_history_tail": list(d.get("tension_history") or [])[-5:],
        },
        "status": {
            k: status.get(k) for k in (
                "last_heard", "last_output", "last_source", "last_urgency",
                "input_reply", "autonomy_rest", "spontaneous", "recalls",
                "memory_spontaneous", "goal_history_count" if False else "goal_total",
                "active_goal_text", "viability_frac_below", "viability_rest_threshold",
            ) if k in status
        },
        "layer_state": {
            "viability": layer.get("viability"), "tensions": layer.get("tensions"),
            "recall_strength": layer.get("recall_strength"),
        },
        "interpretation": {
            "existing_non_language_primitives": [
                "tension (Drive) + ActionGate HOLD/LEAVE(switch)/RECALL",
                "energy/metabolism + floor hold (fatigue/low energy rest)",
                "growth pressure -> LEAVE when safe",
                "viability (feasibility) summary + regulation",
                "rest/fatigue, focus, surprise, self_gain",
                "action_values learned from prediction outcomes",
            ],
            "missing_for_instinct": [
                "no approach/avoid/attachment/safety objects or caregiver representation",
                "no intrinsic curiosity drive toward specific regions/topics",
                "no separation/distress signal tied to a social presence",
                "input hearing has no semantic interpretation; outputs remain fragments/echoes",
            ],
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
