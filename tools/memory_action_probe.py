"""Controlled probe: does a memory recall change later actions?

Two copies of the same Stream state; one gets apply_memory_recall, the other
does not. Run the same number of steps and compare action counts and action
change points. This measures association under a controlled intervention, not
conscious choice.
"""
from __future__ import annotations

import copy
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.stream import Stream  # noqa: E402


def _warm(seed: int, steps: int = 240) -> Stream:
    st = Stream(dim=32)
    st.calibrate(np.zeros((1, st.D)))
    st.rehearse_every = 0
    st.rng = np.random.default_rng(seed)
    for _ in range(steps):
        st.landscape.set_noise_amplitude(0.02)
        st.step()
    return st


def one_trial(seed: int, steps: int = 40, memory_steps: int = 5) -> dict:
    base = _warm(seed)
    a = copy.deepcopy(base)
    b = copy.deepcopy(base)
    b.apply_memory_recall("妈妈抱抱 / 记住约定", 1.0)
    b._memory_action_values = {"recall": 1.0, "hold": 0.0, "leave": 0.0}
    b._memory_action_steps = int(memory_steps)
    ta, tb = [], []
    for _ in range(steps):
        a.landscape.set_noise_amplitude(0.02)
        b.landscape.set_noise_amplitude(0.02)
        a.step()
        b.step()
        ta.append(a.stream_state().get("action"))
        tb.append(b.stream_state().get("action"))
    return {
        "seed": seed,
        "same_end_action": ta[-1] == tb[-1],
        "same_5_action": ta[4] == tb[4] if len(ta) >= 5 else None,
        "different_steps": sum(x != y for x, y in zip(ta, tb)),
        "control": {x: ta.count(x) for x in sorted(set(ta))},
        "recall": {x: tb.count(x) for x in sorted(set(tb))},
    }


def value_trial(seed: int, steps: int = 40) -> dict:
    """Same state, positive vs negative expected memory value."""
    base = _warm(seed)
    pos = copy.deepcopy(base)
    neg = copy.deepcopy(base)
    pos._memory_expected = 1.0
    neg._memory_expected = -1.0
    tp, tn = [], []
    for _ in range(steps):
        pos.landscape.set_noise_amplitude(0.02)
        neg.landscape.set_noise_amplitude(0.02)
        pos.step()
        neg.step()
        tp.append(pos.stream_state().get("action"))
        tn.append(neg.stream_state().get("action"))
    return {"seed": seed,
            "positive_recall": tp.count("recall"),
            "negative_recall": tn.count("recall")}


def main() -> int:
    trials = [one_trial(s) for s in range(20)]
    values = [value_trial(s) for s in range(20)]
    diff = sum(t["different_steps"] for t in trials)
    total = len(trials) * 40
    out = {
        "trials": len(trials),
        "steps_per_trial": 40,
        "different_action_steps": diff,
        "different_share": round(diff / total, 4),
        "same_end_action": sum(t["same_end_action"] for t in trials),
        "value_positive_recall": sum(v["positive_recall"] for v in values),
        "value_negative_recall": sum(v["negative_recall"] for v in values),
        "per_trial": trials,
        "value_trials": values,
    }
    dest = ROOT / "data" / "exp" / "memory_action_probe.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print(json.dumps({k: out[k] for k in
                      ("trials", "different_action_steps",
                       "different_share", "same_end_action",
                       "value_positive_recall", "value_negative_recall")},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
