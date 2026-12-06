"""Controlled POMDP sequence benchmark (2026-12-06).

Latent state cycles; observation aliases pairs, so next observation is not
determined by the current observation alone. This is a controlled task, not
live behavior. Standard terms: POMDP, observation aliasing, pre-quential
evaluation, top-1 accuracy, persistence baseline.
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os = __import__("os")
os.chdir(ROOT)

from src.L5_cognition.transition_model import InterpolatedTransitionModel  # noqa: E402


def _obs(latent: int) -> int:
    return int(latent) // 2


def main() -> int:
    rng = np.random.default_rng(2801)
    n = 5000
    latent = 0
    prev_obs = None
    cur_obs = _obs(latent)
    model = InterpolatedTransitionModel(kappa=3.0)
    hits = {"persistence": 0, "transition": 0}
    coverage = 0
    top5 = 0
    counted = 0
    for _ in range(n):
        # latent transitions: mostly +1, sometimes stays; aliasing hides exact
        if rng.random() < 0.7:
            latent = (latent + 1) % 8
        if rng.random() < 0.05:
            latent = int(rng.integers(0, 8))
        actual = _obs(latent)
        predicted = model.best_next(prev_obs, cur_obs)
        scores = model.predict(prev_obs, cur_obs)
        if actual is not None:
            counted += 1
            hits["persistence"] += int(cur_obs == actual)
            hits["transition"] += int(predicted == actual)
            coverage += int(actual in scores)
            ranked = sorted(scores.items(), key=lambda kv: -kv[1])[:5]
            top5 += int(any(int(z) == actual for z, _ in ranked))
        model.update(prev_obs, cur_obs, actual)
        prev_obs, cur_obs = cur_obs, actual
    out = {
        "protocol": "controlled_pomdp_pre_quential",
        "n": counted,
        "top1_persistence": round(hits["persistence"] / counted, 4),
        "top1_transition_model": round(hits["transition"] / counted, 4),
        "effect_size_pp_transition_minus_persistence":
            round(100 * (hits["transition"] - hits["persistence"]) / counted, 2),
        "coverage_transition": round(coverage / counted, 4),
        "top5_transition": round(top5 / counted, 4),
    }
    dest = pathlib.Path("data/exp/synthetic_pomdp_memory.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
