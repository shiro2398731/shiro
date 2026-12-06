"""Cross-seed validation and C comparison on collected natural transitions.

Rows: 100 seeds x 200 transitions, ordered by seed (no seed column).
- Fit on seeds 1..50, freeze, evaluate seeds 51..100.
- Full pre-quential comparison of transition, self-model, SR, kNN.
- Learning curve over prefix seed counts.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os = __import__("os")
os.chdir(ROOT)

from src.L5_cognition.successor import SuccessorRepresentation  # noqa: E402
from src.L5_cognition.transition_model import InterpolatedTransitionModel  # noqa: E402

STEPS_PER_SEED = 200
WINDOW = 512
K = 8
PATH = pathlib.Path("data/exp/natural_transitions_pilot.jsonl")


class FirstOrderMarkov:
    def __init__(self):
        self.counts = {}

    def predict(self, cur):
        if cur is None:
            return None
        row = self.counts.get(int(cur))
        if not row:
            return None
        best, best_q = None, -1
        for z, q in row.items():
            if q > best_q:
                best, best_q = int(z), int(q)
        return best

    def update(self, cur, nxt):
        if cur is None or nxt is None:
            return
        c, z = int(cur), int(nxt)
        self.counts.setdefault(c, {})
        self.counts[c][z] = self.counts[c].get(z, 0) + 1


class EpisodicKNN:
    def __init__(self):
        self.memory = []

    def update(self, prev, cur, nxt):
        if prev is None or cur is None or nxt is None:
            return
        self.memory.append((int(prev), int(cur), int(nxt)))
        if len(self.memory) > WINDOW:
            self.memory = self.memory[-WINDOW:]

    def predict(self, prev, cur):
        if cur is None or not self.memory:
            return None
        scored = []
        for i, (p, c, z) in enumerate(self.memory):
            if c != int(cur):
                continue
            d = 0 if (prev is not None and p == int(prev)) else 1
            scored.append((d, -(i + 1), int(z)))
        if not scored:
            return None
        scored.sort()
        votes = {}
        for d, neg_t, z in scored[:K]:
            votes[z] = votes.get(z, 0.0) + 1.0 / (1.0 + d)
        return max(votes.items(), key=lambda kv: kv[1])[0]


def wilson(k, n):
    if n <= 0:
        return None
    z = 1.96
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0.0, centre - half), 4),
            round(min(1.0, centre + half), 4))


def fit_models(rows):
    tr = InterpolatedTransitionModel(kappa=5.0)
    sm = FirstOrderMarkov()
    sr = SuccessorRepresentation(alpha=0.1, gamma=0.9)
    knn = EpisodicKNN()
    for r in rows:
        p, c, z = r
        tr.update(p, c, z)
        sm.update(c, z)
        sr.update(c, z)
        knn.update(p, c, z)
    return tr, sm, sr, knn


def eval_frozen(model, rows):
    tr, sm, sr, knn = model
    n = changes = 0
    hits = {"persistence": 0, "self_model": 0, "transition": 0,
            "sr": 0, "knn": 0}
    ch = {"persistence": 0, "self_model": 0, "transition": 0,
          "sr": 0, "knn": 0}
    for p, c, z in rows:
        n += 1
        y = int(z != c)
        changes += y
        preds = {
            "persistence": c,
            "self_model": sm.predict(c),
            "transition": tr.best_next(p, c),
            "sr": sr.predict(c),
            "knn": knn.predict(p, c),
        }
        for k, v in preds.items():
            hits[k] += int(v == z)
            if y:
                ch[k] += int(v == z)
    return n, changes, hits, ch


def eval_prequential(rows):
    tr = InterpolatedTransitionModel(kappa=5.0)
    sm = FirstOrderMarkov()
    sr = SuccessorRepresentation(alpha=0.1, gamma=0.9)
    knn = EpisodicKNN()
    n = changes = 0
    hits = {"persistence": 0, "self_model": 0, "transition": 0,
            "sr": 0, "knn": 0}
    ch = {"persistence": 0, "self_model": 0, "transition": 0,
          "sr": 0, "knn": 0}
    for p, c, z in rows:
        preds = {
            "persistence": c,
            "self_model": sm.predict(c),
            "transition": tr.best_next(p, c),
            "sr": sr.predict(c),
            "knn": knn.predict(p, c),
        }
        n += 1
        y = int(z != c)
        changes += y
        for k, v in preds.items():
            hits[k] += int(v == z)
            if y:
                ch[k] += int(v == z)
        tr.update(p, c, z)
        sm.update(c, z)
        sr.update(c, z)
        knn.update(p, c, z)
    return n, changes, hits, ch


def _summary(n, changes, hits, ch):
    out = {
        "n": n,
        "n_observed_changes": changes,
        "top1": {k: round(v / n, 4) for k, v in hits.items()},
        "conditional_top1": {k: round(v / changes, 4) for k, v in ch.items()},
        "ci95_conditional_transition": wilson(ch["transition"], changes),
        "ci95_conditional_sr": wilson(ch["sr"], changes),
        "ci95_conditional_knn": wilson(ch["knn"], changes),
        "effect_size_pp_transition_minus_persistence":
            round(100 * (hits["transition"] - hits["persistence"]) / n, 2),
    }
    return out


def main() -> int:
    rows = []
    for line in PATH.open(encoding="utf-8"):
        r = json.loads(line)
        rows.append((r.get("prev"), r.get("current"), r.get("next")))
    cut = 50 * STEPS_PER_SEED
    train, test = rows[:cut], rows[cut:]
    model = fit_models(train)
    n_f, ch_f, hits_f, chh_f = eval_frozen(model, test)
    n_p, ch_p, hits_p, chh_p = eval_prequential(rows)
    curve = []
    for seeds in (10, 20, 30, 40, 50, 60, 70, 80, 90, 100):
        n, changes, _, ch = eval_prequential(rows[:seeds * STEPS_PER_SEED])
        curve.append({"seeds": seeds,
                      "conditional_top1_transition":
                          round(ch["transition"] / changes, 4) if changes else None,
                      "changes": changes})
    out = {
        "protocol": "frozen_cross_seed_and_pre_quential",
        "source": str(PATH),
        "train_seeds": 50,
        "test_seeds": 50,
        "frozen_cross_seed": _summary(n_f, ch_f, hits_f, chh_f),
        "full_pre_quential": _summary(n_p, ch_p, hits_p, chh_p),
        "learning_curve": curve,
    }
    dest = pathlib.Path("data/exp/natural_conditional_c.json")
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
