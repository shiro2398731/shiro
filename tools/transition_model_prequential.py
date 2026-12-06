"""Pre-quential comparison of an interpolated transition model (2026-12-06).

Protocol: predict before update, then update with the observed transition.
No held-out reuse, no forced action beyond the labeled ablation.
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


def _top1(pred, actual) -> int:
    return int(pred is not None and actual is not None and int(pred) == int(actual))


def _distribution_loss(scores, actual, candidate_pool):
    """Multiclass Brier and log-loss with a small smoothing floor."""
    if actual is None:
        return None, None
    z = int(actual)
    pool = set(int(x) for x in candidate_pool)
    pool.add(z)
    p = {}
    for u in pool:
        p[u] = float(scores.get(u, 0.0))
    total = sum(p.values())
    if total <= 0:
        p = {u: 1.0 / len(pool) for u in pool}
    else:
        p = {u: v / total for u, v in p.items()}
    floor = 1e-6
    p_actual = max(floor, p.get(z, 0.0))
    brier = 0.0
    for u in pool:
        y = 1.0 if u == z else 0.0
        brier += (p[u] - y) ** 2
    logloss = -math.log(p_actual)
    return brier, logloss


def _mix(a, b, weight_a: float):
    if a is None:
        return b
    if b is None:
        return a
    pa = weight_a * (1.0 if a == b else 0.0)
    pb = (1.0 - weight_a) * (1.0 if b == a else 0.0)
    return a if pa >= pb else b


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--forced-leave", action="store_true")
    args = ap.parse_args()
    st = Stream()
    assert persist.load_l5(st, name=FIXTURE.name)
    st.use_growth_drive = False
    if args.forced_leave:
        st.force_action = 1
    st.rng = np.random.default_rng(2501)
    model = InterpolatedTransitionModel(kappa=5.0)
    prev = None
    n = 0
    hits = {"persistence": 0, "self_model": 0, "transition": 0,
            "mixture": 0}
    coverage = 0
    top5_transition = 0
    brier_transition = 0.0
    logloss_transition = 0.0
    loss_n = 0
    brier_persistence = 0.0
    logloss_persistence = 0.0
    brier_self = 0.0
    logloss_self = 0.0
    for _ in range(1200):
        cur = st.detector.current_attractor
        if cur is None:
            st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
            st.step()
            prev = st.detector.current_attractor
            continue
        self_pred = st.self_model.predict(cur)
        trans_scores = model.predict(prev, cur)
        trans_pred = model.best_next(prev, cur)
        mix_pred = _mix(trans_pred, self_pred, 0.5)
        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        st.step()
        actual = st.detector.current_attractor
        if actual is not None:
            n += 1
            hits["persistence"] += _top1(cur, actual)
            hits["self_model"] += _top1(self_pred, actual)
            hits["transition"] += _top1(trans_pred, actual)
            hits["mixture"] += _top1(mix_pred, actual)
            coverage += int(int(actual) in trans_scores)
            _ranked = sorted(trans_scores.items(), key=lambda kv: -kv[1])[:5]
            top5_transition += int(any(int(z) == int(actual) for z, _ in _ranked))
            _b, _l = _distribution_loss(trans_scores, actual,
                                        list(trans_scores.keys()))
            if _b is not None:
                brier_transition += _b
                logloss_transition += _l
                loss_n += 1
            _bp, _lp = _distribution_loss({int(cur): 1.0}, actual, [int(cur)])
            _bs, _ls = (_distribution_loss({int(self_pred): 1.0}, actual,
                                           [int(self_pred)])
                        if self_pred is not None else (None, None))
            if _bp is not None:
                brier_persistence += _bp
                logloss_persistence += _lp
            if _bs is not None:
                brier_self += _bs
                logloss_self += _ls
        model.update(prev, cur, actual)
        prev = cur
    out = {
        "protocol": "pre_quential",
        "condition": "forced_leave" if args.forced_leave else "natural",
        "n": n,
        "kappa": model.kappa,
        "top1_persistence": round(hits["persistence"] / n, 4) if n else None,
        "top1_self_model": round(hits["self_model"] / n, 4) if n else None,
        "top1_transition_model": round(hits["transition"] / n, 4) if n else None,
        "top1_mixture_transition_self_lambda0.5":
            round(hits["mixture"] / n, 4) if n else None,
        "effect_size_pp_transition_minus_self":
            round(100 * (hits["transition"] - hits["self_model"]) / n, 2) if n else None,
        "coverage_transition": round(coverage / n, 4) if n else None,
        "top5_transition": round(top5_transition / n, 4) if n else None,
        "brier_transition": (round(brier_transition / loss_n, 6)
                             if loss_n else None),
        "logloss_transition": (round(logloss_transition / loss_n, 6)
                               if loss_n else None),
        "brier_persistence": (round(brier_persistence / loss_n, 6)
                              if loss_n else None),
        "logloss_persistence": (round(logloss_persistence / loss_n, 6)
                                if loss_n else None),
        "brier_self_model": (round(brier_self / loss_n, 6)
                             if loss_n else None),
        "logloss_self_model": (round(logloss_self / loss_n, 6)
                               if loss_n else None),
    }
    dest = pathlib.Path(
        f"data/exp/transition_model_prequential_{out['condition']}.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
