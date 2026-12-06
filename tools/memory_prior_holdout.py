"""Held-out evaluation of an episodic-memory prior for next-state prediction.

Terms used in the standard sense:
- prior: distribution over next region from the recalled episodic path
- point prediction: self-model.predict(current)
- mixture model: p(z) = lambda * 1[z = point] + (1 - lambda) * prior(z)
- top-1 accuracy, held-out split

No live process; no forced action; no reward shaping.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import shutil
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


def _norm_prior(w: dict[int, float]) -> dict[int, float]:
    total = sum(float(x) for x in w.values())
    if total <= 0:
        return {}
    return {int(k): float(v) / total for k, v in w.items()}


def _top1(rows, lam: float) -> float:
    ok = 0
    n = 0
    for r in rows:
        actual = r["actual"]
        cand = set(r["prior"])
        if r["point"] is not None:
            cand.add(int(r["point"]))
        if not cand or actual is None or int(actual) not in cand:
            n += 1
            continue
        scores = {}
        for z in cand:
            s = 0.0
            if r["point"] is not None and z == int(r["point"]):
                s += lam
            s += (1.0 - lam) * r["prior"].get(z, 0.0)
            scores[z] = s
        pick = max(scores.items(), key=lambda kv: kv[1])[0]
        ok += int(pick == int(actual))
        n += 1
    return ok / n if n else 0.0


def _top1_current(rows) -> float:
    ok = 0
    n = 0
    for r in rows:
        if r["current"] is None or r["actual"] is None:
            n += 1
            continue
        ok += int(int(r["current"]) == int(r["actual"]))
        n += 1
    return ok / n if n else 0.0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--forced-leave", action="store_true")
    ap.add_argument("--prequential", action="store_true")
    args = ap.parse_args()
    st = Stream()
    assert persist.load_l5(st, name=FIXTURE.name)
    st.use_memory_prior = True
    st.use_growth_drive = False
    if args.forced_leave:
        st.force_action = 1
    st.rng = np.random.default_rng(2401)
    rows = []
    for _ in range(1200):
        current = st.detector.current_attractor
        point = st.self_model.predict(current) if current is not None else None
        prior = _norm_prior(dict(st.memory_prior.weights))
        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        st.step()
        actual = st.detector.current_attractor
        if actual is not None:
            rows.append({"current": None if current is None else int(current),
                         "point": None if point is None else int(point),
                         "prior": prior,
                         "actual": int(actual)})
    n = len(rows)
    if args.prequential:
        # Predictions were made before each update; no train/test reuse.
        self_only = _top1(rows, 1.0)
        prior_only = _top1(rows, 0.0)
        mixture = _top1(rows, 0.5)
        current_only = _top1_current(rows)
        coverage = sum(1 for r in rows if r["actual"] in r["prior"]) / n
        out = {
            "condition": "forced_leave" if args.forced_leave else "natural",
            "protocol": "pre_quential",
            "n": n,
            "lambda_fixed": 0.5,
            "top1_persistence_baseline": round(current_only, 4),
            "top1_self_model_only": round(self_only, 4),
            "top1_prior_only": round(prior_only, 4),
            "top1_mixture": round(mixture, 4),
            "effect_size_pp_mixture_minus_self": round(100 * (mixture - self_only), 2),
            "prior_coverage": round(coverage, 4),
        }
        dest = pathlib.Path(
            f"data/exp/memory_prior_prequential_{out['condition']}.json")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    cut = int(n * 0.7)
    train, test = rows[:cut], rows[cut:]
    grid = [i / 100.0 for i in range(101)]
    best_lambda = max(grid, key=lambda lam: _top1(train, lam))
    self_only = _top1(test, 1.0)
    prior_only = _top1(test, 0.0)
    mixture = _top1(test, best_lambda)
    current_only = _top1_current(test)
    coverage = sum(1 for r in test if r["actual"] in r["prior"]) / len(test)
    out = {
        "condition": "forced_leave" if args.forced_leave else "natural",
        "n_total": n,
        "n_train": len(train),
        "n_test": len(test),
        "lambda_selected_on_train": best_lambda,
        "top1_persistence_baseline": round(current_only, 4),
        "top1_self_model_only": round(self_only, 4),
        "top1_prior_only": round(prior_only, 4),
        "top1_mixture": round(mixture, 4),
        "effect_size_pp_mixture_minus_self": round(100 * (mixture - self_only), 2),
        "prior_coverage_test": round(coverage, 4),
    }
    dest = pathlib.Path(
        f"data/exp/memory_prior_holdout_{out['condition']}.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
