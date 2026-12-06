"""Second-order transition model validation on natural transitions (2026-12-06).

Train on first 100-seed collection; freeze; test on the new held-out 100 seeds.
Also report full pre-quential. First-order transition is the paired baseline.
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

from src.L5_cognition.transition_model import InterpolatedTransitionModel  # noqa: E402
from src.L5_cognition.transition_model2 import SecondOrderTransitionModel  # noqa: E402

TRAIN = pathlib.Path("data/exp/natural_transitions_pilot.jsonl")
TEST = pathlib.Path("data/exp/natural_validation_transitions.jsonl")


def load(path):
    rows = []
    for line in path.open(encoding="utf-8"):
        r = json.loads(line)
        rows.append((r.get("prev"), r.get("current"), r.get("next")))
    return rows


def _wilson(k, n):
    if n <= 0:
        return None
    z = 1.96
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0.0, c - h), 4), round(min(1.0, c + h), 4))


def fit(train):
    m1 = InterpolatedTransitionModel(kappa=5.0)
    m2 = SecondOrderTransitionModel(kappa=5.0)
    p2 = None
    for p1, cur, nxt in train:
        m1.update(p1, cur, nxt)
        m2.update(p2, p1, cur, nxt)
        p2 = p1
    return m1, m2


def evalfrozen(models, test):
    m1, m2 = models
    p2 = None
    n = changes = 0
    h1 = h2 = c1 = c2 = 0
    for p1, cur, nxt in test:
        if cur is not None and nxt is not None:
            n += 1
            y = int(nxt != cur)
            changes += y
            q1 = m1.best_next(p1, cur)
            q2 = m2.best_next(p2, p1, cur)
            h1 += int(q1 == nxt)
            h2 += int(q2 == nxt)
            if y:
                c1 += int(q1 == nxt)
                c2 += int(q2 == nxt)
        p2 = p1
    return n, changes, h1, h2, c1, c2


def evalprequential(rows):
    m1 = InterpolatedTransitionModel(kappa=5.0)
    m2 = SecondOrderTransitionModel(kappa=5.0)
    p2 = None
    n = changes = 0
    h1 = h2 = c1 = c2 = 0
    for p1, cur, nxt in rows:
        if cur is not None and nxt is not None:
            n += 1
            y = int(nxt != cur)
            changes += y
            q1 = m1.best_next(p1, cur)
            q2 = m2.best_next(p2, p1, cur)
            h1 += int(q1 == nxt)
            h2 += int(q2 == nxt)
            if y:
                c1 += int(q1 == nxt)
                c2 += int(q2 == nxt)
            m1.update(p1, cur, nxt)
            m2.update(p2, p1, cur, nxt)
        p2 = p1
    return n, changes, h1, h2, c1, c2


def main() -> int:
    train, test = load(TRAIN), load(TEST)
    models = fit(train)
    nf, cf, hf1, hf2, cf1, cf2 = evalfrozen(models, test)
    np, cp, hp1, hp2, cp1, cp2 = evalprequential(train + test)
    out = {
        "protocol": "cross_seed_frozen_and_pre_quential",
        "train": str(TRAIN),
        "test": str(TEST),
        "frozen_cross_seed": {
            "n": nf,
            "n_observed_changes": cf,
            "top1_first_order": round(hf1 / nf, 4) if nf else None,
            "top1_second_order": round(hf2 / nf, 4) if nf else None,
            "conditional_first_order": round(cf1 / cf, 4) if cf else None,
            "conditional_second_order": round(cf2 / cf, 4) if cf else None,
            "ci95_conditional_second": _wilson(cf2, cf),
        },
        "full_pre_quential": {
            "n": np,
            "n_observed_changes": cp,
            "top1_first_order": round(hp1 / np, 4) if np else None,
            "top1_second_order": round(hp2 / np, 4) if np else None,
            "conditional_first_order": round(cp1 / cp, 4) if cp else None,
            "conditional_second_order": round(cp2 / cp, 4) if cp else None,
            "ci95_conditional_second": _wilson(cp2, cp),
        },
    }
    dest = pathlib.Path("data/exp/second_order_transition_validation.json")
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
