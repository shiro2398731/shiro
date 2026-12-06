"""Stream A/B of the optional transition prediction source (2026-12-07).

Each seed gets two fresh copies of the fixture: default self-model and
transition-model prediction. Natural policy, no forced action, no reward.
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os = __import__("os")
os.chdir(ROOT)

from src.common import persist  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

FIXTURE = pathlib.Path("data/state/l5_test_fixture.pkl")
if not FIXTURE.exists():
    FIXTURE = pathlib.Path("data/state/l5.pkl")


def run(use_transition: bool, seed: int, steps: int):
    st = Stream()
    assert persist.load_l5(st, name=FIXTURE.name)
    st.use_transition_model = use_transition
    st.use_growth_drive = False
    st.rng = np.random.default_rng(seed)
    gains = []
    hits = []
    acts = collections.Counter()
    for _ in range(steps):
        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        st.step()
        gains.append(float(st.self_gain.gain()))
        if st._last_prediction_hit is not None:
            hits.append(int(bool(st._last_prediction_hit)))
        acts[str(int(st._action))] += 1
    return {
        "self_gain_mean": round(float(np.mean(gains)), 4) if gains else None,
        "self_gain_last": round(gains[-1], 4) if gains else None,
        "prediction_hit_rate": round(float(np.mean(hits)), 4) if hits else None,
        "actions": dict(acts),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed-start", type=int, default=4101)
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--steps", type=int, default=200)
    args = ap.parse_args()
    rows = []
    for i in range(args.seeds):
        seed = args.seed_start + i
        base = run(False, seed, args.steps)
        trans = run(True, seed, args.steps)
        rows.append({"seed": seed, "default": base, "transition": trans})
        print(seed, base["self_gain_mean"], trans["self_gain_mean"], flush=True)
    n = len(rows)
    base_mean = sum(r["default"]["self_gain_mean"] for r in rows) / n
    trans_mean = sum(r["transition"]["self_gain_mean"] for r in rows) / n
    out = {
        "protocol": "natural_stream_ab",
        "seeds": args.seeds,
        "steps_per_seed": args.steps,
        "mean_self_gain_default": round(base_mean, 4),
        "mean_self_gain_transition": round(trans_mean, 4),
        "effect_size_pp_transition_minus_default":
            round(100 * (trans_mean - base_mean), 2),
        "rows": rows,
    }
    dest = pathlib.Path("data/exp/stream_transition_ab.json")
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
