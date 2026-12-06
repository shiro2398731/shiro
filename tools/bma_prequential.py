"""Bayesian model averaging over next-state predictive distributions (2026-12-06).

Models:
  persistence: one-hot at current
  self_model: one-hot at self_model.predict(current)
  transition: interpolated transition-model distribution

At each step, the current posterior weights produce a mixture before the
observation; after the observation, weights are updated by the predictive
likelihood. This is pre-quential (predict, then update).
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os = __import__("os")
os.chdir(ROOT)

from src.common import persist  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402
from src.L5_cognition.transition_model import InterpolatedTransitionModel  # noqa: E402

FIXTURE = pathlib.Path("data/state/l5_test_fixture.pkl")
if not FIXTURE.exists():
    FIXTURE = pathlib.Path("data/state/l5.pkl")
FLOOR = 1e-6


def _norm(d):
    total = sum(float(v) for v in d.values())
    if total <= 0:
        return {}
    return {int(k): float(v) / total for k, v in d.items()}


def _pick(dist):
    if not dist:
        return None
    best = None
    best_q = -1.0
    for z, q in dist.items():
        if float(q) > best_q:
            best = int(z)
            best_q = float(q)
    return best


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--forced-leave", action="store_true")
    ap.add_argument("--epsilon", type=float, default=0.0)
    ap.add_argument("--steps", type=int, default=1200)
    ap.add_argument("--seed", type=int, default=2901)
    args = ap.parse_args()
    st = Stream()
    assert persist.load_l5(st, name=FIXTURE.name)
    st.use_growth_drive = False
    if args.forced_leave:
        st.force_action = 1
    st.rng = np.random.default_rng(args.seed)
    policy_rng = np.random.default_rng(args.seed + 1)
    model = InterpolatedTransitionModel(kappa=5.0)
    prior = np.array([1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0])
    prev = None
    n = 0
    hits = {"persistence": 0, "self_model": 0,
            "transition": 0, "bma": 0}
    for _ in range(args.steps):
        cur = st.detector.current_attractor
        if cur is None:
            if args.epsilon > 0:
                st.force_action = None
            st.step()
            prev = st.detector.current_attractor
            continue
        self_pred = st.self_model.predict(cur)
        trans_scores = _norm(model.predict(prev, cur))
        dists = [
            {int(cur): 1.0},
            ({int(self_pred): 1.0} if self_pred is not None else {}),
            dict(trans_scores),
        ]
        # BMA predictive distribution from current posterior weights.
        bma = {}
        for i, d in enumerate(dists):
            for z, q in d.items():
                bma[z] = bma.get(z, 0.0) + float(prior[i]) * float(q)
        bma_pred = _pick(bma)
        if args.epsilon > 0.0:
            if policy_rng.random() < args.epsilon:
                st.force_action = int(policy_rng.integers(0, 3))
            else:
                st.force_action = None
        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        st.step()
        actual = st.detector.current_attractor
        if actual is not None:
            n += 1
            a = int(actual)
            hits["persistence"] += int(int(cur) == a)
            hits["self_model"] += int(self_pred is not None and int(self_pred) == a)
            hits["transition"] += int(_pick(trans_scores) == a)
            hits["bma"] += int(bma_pred is not None and int(bma_pred) == a)
            # posterior update with smoothed likelihood
            for i, d in enumerate(dists):
                p = float(d.get(a, 0.0))
                prior[i] *= max(FLOOR, p)
            prior = np.maximum(prior, FLOOR)
            prior = prior / prior.sum()
        model.update(prev, cur, actual)
        prev = cur
    condition = ("forced_leave" if args.forced_leave
                 else (f"epsilon_{args.epsilon:g}" if args.epsilon > 0
                       else "natural"))
    out = {
        "protocol": "pre_quential",
        "condition": condition,
        "n": n,
        "bma_models": ["persistence", "self_model", "transition"],
        "top1_persistence": round(hits["persistence"] / n, 4) if n else None,
        "top1_self_model": round(hits["self_model"] / n, 4) if n else None,
        "top1_transition_model": round(hits["transition"] / n, 4) if n else None,
        "top1_bma": round(hits["bma"] / n, 4) if n else None,
        "effect_size_pp_bma_minus_persistence":
            round(100 * (hits["bma"] - hits["persistence"]) / n, 2) if n else None,
        "final_posterior": [round(float(x), 4) for x in prior],
    }
    dest = pathlib.Path(f"data/exp/bma_prequential_{condition}.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
