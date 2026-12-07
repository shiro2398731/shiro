"""Self-model confidence calibration audit (2026-12-07).

Raw confidence from OnlineSelfModel is compared with prediction hits on a
temporal split. Calibration: histogram binning on the first half, evaluated
on the second half. Standard terms: ECE, Brier score, held-out calibration.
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

from src.common import persist  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

FIXTURE = pathlib.Path("data/state/l5_test_fixture.pkl")
if not FIXTURE.exists():
    FIXTURE = pathlib.Path("data/state/l5.pkl")


def ece(pairs, bins=10):
    buckets = [[] for _ in range(bins)]
    for c, y in pairs:
        buckets[min(bins - 1, max(0, int(c * bins)))].append((c, y))
    total = float(len(pairs))
    out = 0.0
    for b in buckets:
        if b:
            out += (len(b) / total) * abs(sum(c for c, y in b) / len(b)
                                              - sum(y for c, y in b) / len(b))
    return out


def brier(pairs):
    return sum((c - y) ** 2 for c, y in pairs) / len(pairs)


def main() -> int:
    st = Stream()
    assert persist.load_l5(st, name=FIXTURE.name)
    st.use_growth_drive = False
    st.rng = np.random.default_rng(4101)
    pairs = []
    for _ in range(2000):
        cur = st.detector.current_attractor
        conf = st.self_model.confidence(cur) if cur is not None else 0.0
        pred = st.self_model.predict(cur) if cur is not None else None
        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        st.step()
        post = st.detector.current_attractor
        if cur is not None and post is not None and pred is not None:
            pairs.append((float(conf), int(pred == post)))
    cut = len(pairs) // 2
    train, test = pairs[:cut], pairs[cut:]
    # histogram binning: empirical hit rate per confidence bin on train
    bins = 10
    tables = []
    for b in range(bins):
        rows = [(c, y) for c, y in train if min(bins - 1, max(0, int(c * bins))) == b]
        tables.append(sum(y for c, y in rows) / len(rows) if rows else None)
    calibrated = []
    for c, y in test:
        b = min(bins - 1, max(0, int(c * bins)))
        q = tables[b] if tables[b] is not None else c
        calibrated.append((float(q), y))
    out = {
        "protocol": "temporal_holdout_confidence_calibration",
        "n_train": len(train),
        "n_test": len(test),
        "raw": {"mean_conf": round(sum(c for c, y in test) / len(test), 4),
                "hit_rate": round(sum(y for c, y in test) / len(test), 4),
                "ece": round(ece(test), 4),
                "brier": round(brier(test), 4)},
        "calibrated": {
            "mean_conf": round(sum(c for c, y in calibrated) / len(calibrated), 4),
            "hit_rate": round(sum(y for c, y in calibrated) / len(calibrated), 4),
            "ece": round(ece(calibrated), 4),
            "brier": round(brier(calibrated), 4)},
    }
    dest = pathlib.Path("data/exp/confidence_calibration.json")
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
