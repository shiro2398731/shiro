"""Natural transition collection (B), 2026-12-06.

Natural policy only: no forced action, no reward shaping. Each seed starts
from the same fixture; transitions are recorded for later conditional-model
evaluation. This is a data-collection harness, not a predictor result.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--steps", type=int, default=5000)
    ap.add_argument("--seed-start", type=int, default=0)
    ap.add_argument("--out", default="data/exp/natural_collection_pilot.json")
    args = ap.parse_args()
    out_rows = []
    all_transitions = []
    full_path = pathlib.Path(args.out)
    t0 = time.time()
    for seed in range(1, args.seeds + 1):
        actual_seed = 4000 + args.seed_start + seed
        st = Stream()
        assert persist.load_l5(st, name=FIXTURE.name)
        st.use_growth_drive = False
        st.rng = np.random.default_rng(actual_seed)
        prev = None
        n = 0
        changes = 0
        trans = []
        for _ in range(args.steps):
            cur = st.detector.current_attractor
            st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
            st.step()
            post = st.detector.current_attractor
            if cur is not None and post is not None:
                n += 1
                changes += int(int(post) != int(cur))
                trans.append([None if prev is None else int(prev),
                              int(cur), int(post)])
            prev = cur
        out_rows.append({"seed": actual_seed, "n": n,
                         "observed_changes": changes,
                         "change_rate": round(changes / n, 6) if n else None,
                         "runtime_s": round(time.time() - t0, 2)})
        all_transitions.extend(trans)
        print("seed", seed, out_rows[-1], flush=True)
    out = {"protocol": "natural_policy_collection",
           "fixture": FIXTURE.name,
           "steps_per_seed": args.steps,
           "seed_start": args.seed_start,
           "seeds": args.seeds,
           "total_transitions": len(all_transitions),
           "total_changes": sum(r["observed_changes"] for r in out_rows),
           "rows": out_rows}
    full_path.parent.mkdir(parents=True, exist_ok=True)
    full_path.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                         encoding="utf-8")
    with full_path.with_suffix(".jsonl").open("w", encoding="utf-8") as fh:
        for seed_row, trans in zip(out_rows, []):
            pass
    # compact transition file for later conditional fitting
    with full_path.with_name(full_path.stem + "_transitions.jsonl").open(
            "w", encoding="utf-8") as fh:
        for prev, cur, post in all_transitions:
            fh.write(json.dumps({"prev": prev, "current": cur, "next": post}) + "\n")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
