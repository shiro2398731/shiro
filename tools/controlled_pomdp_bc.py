"""Controlled POMDP (A) for B and C (2026-12-06).

A: latent Markov chain with frequent transitions and observation aliasing.
B: enough observed changes to estimate conditional top-1 with Wilson CI.
C: compare transition model, TD successor representation, episodic kNN.

Pre-quential: predict next observation, then update. This is a controlled
task, not live behavior. Standard terms only.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os = __import__("os")
os.chdir(ROOT)

from src.L5_cognition.successor import SuccessorRepresentation  # noqa: E402
from src.L5_cognition.transition_model import InterpolatedTransitionModel  # noqa: E402

N_LATENT = 12
N_OBS = 6
N = 20000
WINDOW = 512
K = 8


def _obs(latent: int) -> int:
    return int(latent) // 2


class FirstOrderMarkov:
    """First-order Markov self-model baseline: p(next | current)."""

    def __init__(self):
        self.counts: dict[int, dict[int, int]] = {}

    def predict(self, cur):
        if cur is None:
            return None
        row = self.counts.get(int(cur))
        if not row:
            return None
        best = None
        best_q = -1
        for z, q in row.items():
            if q > best_q:
                best = int(z)
                best_q = int(q)
        return best

    def update(self, cur, nxt) -> None:
        if cur is None or nxt is None:
            return
        c, z = int(cur), int(nxt)
        self.counts.setdefault(c, {})
        self.counts[c][z] = self.counts[c].get(z, 0) + 1


class EpisodicKNN:
    """Episodic memory with exact context distance and recency window."""

    def __init__(self, k: int = K, window: int = WINDOW):
        self.k = int(k)
        self.window = int(window)
        self.memory: list[tuple[int, int, int]] = []

    def update(self, prev, cur, nxt) -> None:
        if prev is None or cur is None or nxt is None:
            return
        self.memory.append((int(prev), int(cur), int(nxt)))
        if len(self.memory) > self.window:
            self.memory = self.memory[-self.window:]

    def predict(self, prev, cur):
        if cur is None or not self.memory:
            return None
        scored = []
        for i, (p, c, z) in enumerate(self.memory):
            if c != int(cur):
                continue
            d = 0 if (prev is not None and p == int(prev)) else 1
            recency = i + 1
            scored.append((d, -recency, int(z)))
        if not scored:
            return None
        scored.sort()
        votes: dict[int, float] = {}
        for d, neg_t, z in scored[:self.k]:
            w = 1.0 / (1.0 + d) + 0.01 * (1.0 + float(-neg_t) / len(self.memory))
            votes[z] = votes.get(z, 0.0) + w
        best = None
        best_q = -1.0
        for z, q in votes.items():
            if q > best_q:
                best, best_q = z, q
        return best


def _wilson(k: int, n: int, z: float = 1.96):
    if n <= 0:
        return None
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (round(max(0.0, centre - half), 4),
            round(min(1.0, centre + half), 4))


def main() -> int:
    rng = np.random.default_rng(3301)
    latent = 0
    prev_obs = None
    cur_obs = _obs(latent)
    transition = InterpolatedTransitionModel(kappa=3.0)
    sr = SuccessorRepresentation(alpha=0.1, gamma=0.9)
    knn = EpisodicKNN()
    self_model = FirstOrderMarkov()
    hits = {"persistence": 0, "self_model": 0, "transition": 0,
            "sr": 0, "knn": 0}
    change_hits = {"persistence": 0, "self_model": 0, "transition": 0,
                   "sr": 0, "knn": 0}
    n = 0
    changes = 0
    for _ in range(N):
        if rng.random() < 0.7:
            latent = (latent + 1) % N_LATENT
        if rng.random() < 0.05:
            latent = int(rng.integers(0, N_LATENT))
        actual = _obs(latent)
        p_trans = transition.best_next(prev_obs, cur_obs)
        p_sr = sr.predict(cur_obs)
        p_knn = knn.predict(prev_obs, cur_obs)
        p_self = self_model.predict(cur_obs)
        if actual is not None:
            n += 1
            y_change = int(actual != cur_obs)
            changes += y_change
            hits["persistence"] += int(cur_obs == actual)
            hits["self_model"] += int(p_self == actual)
            hits["transition"] += int(p_trans == actual)
            hits["sr"] += int(p_sr == actual)
            hits["knn"] += int(p_knn == actual)
            if y_change:
                change_hits["persistence"] += int(cur_obs == actual)
                change_hits["self_model"] += int(p_self == actual)
                change_hits["transition"] += int(p_trans == actual)
                change_hits["sr"] += int(p_sr == actual)
                change_hits["knn"] += int(p_knn == actual)
        transition.update(prev_obs, cur_obs, actual)
        self_model.update(cur_obs, actual)
        sr.update(cur_obs, actual)
        knn.update(prev_obs, cur_obs, actual)
        prev_obs, cur_obs = cur_obs, actual
    out = {
        "protocol": "controlled_pomdp_pre_quential",
        "condition": "A_high_change_aliasing",
        "n": n,
        "n_observed_changes": changes,
        "change_rate": round(changes / n, 4),
        "top1_persistence": round(hits["persistence"] / n, 4),
        "top1_self_model": round(hits["self_model"] / n, 4),
        "top1_transition_model": round(hits["transition"] / n, 4),
        "top1_successor_representation": round(hits["sr"] / n, 4),
        "top1_episodic_knn": round(hits["knn"] / n, 4),
        "effect_size_pp_transition_minus_persistence":
            round(100 * (hits["transition"] - hits["persistence"]) / n, 2),
        "effect_size_pp_sr_minus_persistence":
            round(100 * (hits["sr"] - hits["persistence"]) / n, 2),
        "effect_size_pp_knn_minus_persistence":
            round(100 * (hits["knn"] - hits["persistence"]) / n, 2),
        "conditional_top1_transition":
            round(change_hits["transition"] / changes, 4),
        "conditional_top1_self_model":
            round(change_hits["self_model"] / changes, 4),
        "conditional_top1_sr":
            round(change_hits["sr"] / changes, 4),
        "conditional_top1_knn":
            round(change_hits["knn"] / changes, 4),
        "ci95_transition_on_changes":
            _wilson(change_hits["transition"], changes),
        "ci95_self_model_on_changes":
            _wilson(change_hits["self_model"], changes),
        "ci95_sr_on_changes":
            _wilson(change_hits["sr"], changes),
        "ci95_knn_on_changes":
            _wilson(change_hits["knn"], changes),
    }
    dest = pathlib.Path("data/exp/controlled_pomdp_bc.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
