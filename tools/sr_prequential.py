"""Pre-quential comparison including a successor representation (2026-12-06).

Predictors: persistence, self-model point, interpolated transition model,
successor representation. Update after prediction. No reward shaping.
"""
from __future__ import annotations

import argparse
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
from src.L5_cognition.successor import SuccessorRepresentation  # noqa: E402
from src.L5_cognition.transition_model import InterpolatedTransitionModel  # noqa: E402

FIXTURE = pathlib.Path("data/state/l5_test_fixture.pkl")
if not FIXTURE.exists():
    FIXTURE = pathlib.Path("data/state/l5.pkl")


def _top1(pred, actual) -> int:
    return int(pred is not None and actual is not None and int(pred) == int(actual))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--forced-leave", action="store_true")
    ap.add_argument("--steps", type=int, default=1200)
    ap.add_argument("--seed", type=int, default=3201)
    args = ap.parse_args()
    st = Stream()
    assert persist.load_l5(st, name=FIXTURE.name)
    st.use_growth_drive = False
    if args.forced_leave:
        st.force_action = 1
    st.rng = np.random.default_rng(args.seed)
    model = InterpolatedTransitionModel(kappa=5.0)
    sr = SuccessorRepresentation(alpha=0.1, gamma=0.9)
    prev = None
    n = 0
    hits = {"persistence": 0, "self_model": 0,
            "transition": 0, "successor": 0}
    for _ in range(args.steps):
        cur = st.detector.current_attractor
        if cur is None:
            st.step()
            prev = st.detector.current_attractor
            continue
        self_pred = st.self_model.predict(cur)
        trans_pred = model.best_next(prev, cur)
        sr_pred = sr.predict(cur)
        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        st.step()
        actual = st.detector.current_attractor
        if actual is not None:
            n += 1
            hits["persistence"] += _top1(cur, actual)
            hits["self_model"] += _top1(self_pred, actual)
            hits["transition"] += _top1(trans_pred, actual)
            hits["successor"] += _top1(sr_pred, actual)
        model.update(prev, cur, actual)
        sr.update(cur, actual)
        prev = cur
    out = {
        "protocol": "pre_quential",
        "condition": "forced_leave" if args.forced_leave else "natural",
        "n": n,
        "top1_persistence": round(hits["persistence"] / n, 4) if n else None,
        "top1_self_model": round(hits["self_model"] / n, 4) if n else None,
        "top1_transition_model": round(hits["transition"] / n, 4) if n else None,
        "top1_successor_representation":
            round(hits["successor"] / n, 4) if n else None,
        "effect_size_pp_sr_minus_persistence":
            round(100 * (hits["successor"] - hits["persistence"]) / n, 2) if n else None,
    }
    dest = pathlib.Path(
        f"data/exp/sr_prequential_{out['condition']}.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
