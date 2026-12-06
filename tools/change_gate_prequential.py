"""Pre-quential evaluation of a change gate (2026-12-06).

At each step:
  prediction = transition_pred if gate p(change) >= 0.5 else current
  then update gate/transition model with the observed transition.

No held-out reuse; no forced action beyond the forced-LEAVE ablation.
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
from src.L5_cognition.change_gate import OnlineLogisticGate  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402
from src.L5_cognition.transition_model import InterpolatedTransitionModel  # noqa: E402

FIXTURE = pathlib.Path("data/state/l5_test_fixture.pkl")
if not FIXTURE.exists():
    FIXTURE = pathlib.Path("data/state/l5.pkl")
N_FEATURES = 6


def _features(since_change, scores, trans_pred, self_pred):
    if scores:
        conf = max(scores.values())
        total = sum(scores.values())
        ent = 0.0
        for p in scores.values():
            q = float(p) / total
            if q > 0:
                ent -= q * math.log(q)
        ent = ent / math.log(len(scores)) if len(scores) > 1 else 0.0
        support = len(scores)
    else:
        conf = 0.0
        ent = 0.0
        support = 0
    agree = 1.0 if (trans_pred is not None and self_pred is not None
                    and int(trans_pred) == int(self_pred)) else 0.0
    return [1.0, math.log1p(float(since_change)), float(conf), float(ent),
            math.log1p(float(support)), agree]


def _top1(pred, actual) -> int:
    return int(pred is not None and actual is not None and int(pred) == int(actual))


def _wilson(k: int, n: int, z: float = 1.96):
    """95% Wilson score interval for a binomial proportion."""
    if n <= 0:
        return None
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (round(max(0.0, centre - half), 4),
            round(min(1.0, centre + half), 4))


def _ece(pairs, bins: int = 10) -> float:
    """Expected calibration error for p(change) with equal-width bins."""
    if not pairs:
        return 0.0
    buckets = [[] for _ in range(bins)]
    for p, y in pairs:
        idx = min(bins - 1, max(0, int(float(p) * bins)))
        buckets[idx].append((float(p), float(y)))
    total = float(len(pairs))
    ece = 0.0
    for b in buckets:
        if b:
            mean_p = sum(x[0] for x in b) / len(b)
            mean_y = sum(x[1] for x in b) / len(b)
            ece += (len(b) / total) * abs(mean_p - mean_y)
    return ece


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--forced-leave", action="store_true")
    ap.add_argument("--threshold", type=float, default=0.5)
    ap.add_argument("--steps", type=int, default=1200)
    ap.add_argument("--epsilon", type=float, default=0.0,
                    help="epsilon-greedy behavior policy for evaluation only")
    ap.add_argument("--seed", type=int, default=2601)
    args = ap.parse_args()
    st = Stream()
    assert persist.load_l5(st, name=FIXTURE.name)
    st.use_growth_drive = False
    if args.forced_leave:
        st.force_action = 1
    st.rng = np.random.default_rng(args.seed)
    policy_rng = np.random.default_rng(args.seed + 1)
    model = InterpolatedTransitionModel(kappa=5.0)
    gate = OnlineLogisticGate(N_FEATURES, lr=0.1)
    prev = None
    since_change = 0
    n = 0
    hits = {"persistence": 0, "self_model": 0, "transition": 0,
            "gate": 0}
    changes = 0
    pred_changes = 0
    tp = fp = fn = tn = 0
    brier = 0.0
    change_n = 0
    change_hits = {"persistence": 0, "self_model": 0,
                   "transition": 0, "gate": 0}
    mcn_b = 0
    mcn_c = 0
    calibration_pairs = []
    for _ in range(args.steps):
        cur = st.detector.current_attractor
        if cur is None:
            st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
            st.step()
            prev = st.detector.current_attractor
            continue
        self_pred = st.self_model.predict(cur)
        scores = model.predict(prev, cur)
        trans_pred = model.best_next(prev, cur)
        x = _features(since_change, scores, trans_pred, self_pred)
        p_change = gate.predict_proba(x)
        chosen = trans_pred if p_change >= args.threshold else cur
        if p_change >= args.threshold:
            pred_changes += 1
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
            y_change = int(int(actual) != int(cur))
            changes += y_change
            _pred_change = int(p_change >= args.threshold)
            if _pred_change and y_change:
                tp += 1
            elif _pred_change and not y_change:
                fp += 1
            elif (not _pred_change) and y_change:
                fn += 1
            else:
                tn += 1
            brier += (float(p_change) - float(y_change)) ** 2
            calibration_pairs.append((float(p_change), float(y_change)))
            hits["persistence"] += _top1(cur, actual)
            hits["self_model"] += _top1(self_pred, actual)
            hits["transition"] += _top1(trans_pred, actual)
            hits["gate"] += _top1(chosen, actual)
            _p_correct = _top1(cur, actual)
            _g_correct = _top1(chosen, actual)
            if _g_correct and not _p_correct:
                mcn_b += 1
            elif _p_correct and not _g_correct:
                mcn_c += 1
            if y_change:
                change_n += 1
                change_hits["persistence"] += _top1(cur, actual)
                change_hits["self_model"] += _top1(self_pred, actual)
                change_hits["transition"] += _top1(trans_pred, actual)
                change_hits["gate"] += _top1(chosen, actual)
            gate.update(x, y_change)
            since_change = since_change + 1 if y_change == 0 else 0
        model.update(prev, cur, actual)
        prev = cur
    condition = ("forced_leave" if args.forced_leave
                 else (f"epsilon_{args.epsilon:g}_seed_{args.seed}"
                       if args.epsilon > 0 else
                       (f"natural_seed_{args.seed}" if args.seed != 2601
                        else "natural")))
    condition = f"{condition}_t{args.threshold:g}"
    out = {
        "protocol": "pre_quential",
        "condition": condition,
        "epsilon_behavior_policy": args.epsilon,
        "n": n,
        "gate_threshold": args.threshold,
        "observed_change_rate": round(changes / n, 4) if n else None,
        "predicted_change_rate": round(pred_changes / n, 4) if n else None,
        "change_detection_precision": round(tp / (tp + fp), 4) if (tp + fp) else None,
        "change_detection_recall": round(tp / (tp + fn), 4) if (tp + fn) else None,
        "change_detection_mcc": (round(
            (tp * tn - fp * fn) /
            math.sqrt(float((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))), 4)
            if (tp + fp) and (tp + fn) and (tn + fp) and (tn + fn) else None),
        "brier_score_change": round(brier / n, 6) if n else None,
        "ece_change_10bins": round(_ece(calibration_pairs, 10), 6),
        "top1_persistence": round(hits["persistence"] / n, 4) if n else None,
        "top1_self_model": round(hits["self_model"] / n, 4) if n else None,
        "top1_transition_model": round(hits["transition"] / n, 4) if n else None,
        "top1_change_gate": round(hits["gate"] / n, 4) if n else None,
        "effect_size_pp_gate_minus_persistence":
            round(100 * (hits["gate"] - hits["persistence"]) / n, 2) if n else None,
        "effect_size_pp_gate_minus_transition":
            round(100 * (hits["gate"] - hits["transition"]) / n, 2) if n else None,
        "n_observed_changes": change_n,
        "top1_persistence_on_changes":
            round(change_hits["persistence"] / change_n, 4) if change_n else None,
        "top1_self_model_on_changes":
            round(change_hits["self_model"] / change_n, 4) if change_n else None,
        "top1_transition_on_changes":
            round(change_hits["transition"] / change_n, 4) if change_n else None,
        "top1_gate_on_changes":
            round(change_hits["gate"] / change_n, 4) if change_n else None,
        "ci95_transition_on_changes":
            _wilson(change_hits["transition"], change_n),
        "ci95_self_model_on_changes":
            _wilson(change_hits["self_model"], change_n),
        "ci95_gate_on_changes":
            _wilson(change_hits["gate"], change_n),
        "mcnemar_b_gate_only": mcn_b,
        "mcnemar_c_persistence_only": mcn_c,
        "mcnemar_chi2": (round((abs(mcn_b - mcn_c) - 1.0) ** 2 /
                               (mcn_b + mcn_c), 4)
                         if (mcn_b + mcn_c) else None),
        "mcnemar_p": (round(math.erfc(math.sqrt(
            ((abs(mcn_b - mcn_c) - 1.0) ** 2 /
             (mcn_b + mcn_c)) / 2.0)), 6)
            if (mcn_b + mcn_c) else None),
    }
    dest = pathlib.Path(
        f"data/exp/change_gate_prequential_{out['condition']}.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
