"""Pre-quential conditional evaluation on collected natural transitions (B).

Input: JSONL rows from tools/natural_collection.py with prev/current/next.
No row is used before its prediction; models update after the observed next.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys
import argparse

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os = __import__("os")
os.chdir(ROOT)

from src.L5_cognition.transition_model import InterpolatedTransitionModel  # noqa: E402


class FirstOrderMarkov:
    def __init__(self):
        self.counts = {}

    def predict(self, cur):
        if cur is None:
            return None
        row = self.counts.get(int(cur))
        if not row:
            return None
        return max(row.items(), key=lambda kv: kv[1])[0]

    def update(self, cur, nxt):
        if cur is None or nxt is None:
            return
        c, z = int(cur), int(nxt)
        self.counts.setdefault(c, {})
        self.counts[c][z] = self.counts[c].get(z, 0) + 1


def wilson(k, n):
    if n <= 0:
        return None
    z = 1.96
    p = k / n
    d = 1 + z * z / n
    center = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0.0, center - half), 4),
            round(min(1.0, center + half), 4))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/exp/natural_transitions_pilot.jsonl")
    ap.add_argument("--out", default="data/exp/natural_conditional.json")
    args = ap.parse_args()
    path = pathlib.Path(args.input)
    if not path.exists():
        raise SystemExit("no collected transitions")
    model = InterpolatedTransitionModel(kappa=5.0)
    self_model = FirstOrderMarkov()
    n = 0
    changes = 0
    hits = {"persistence": 0, "self_model": 0, "transition": 0}
    ch = {"persistence": 0, "self_model": 0, "transition": 0}
    for line in path.open(encoding="utf-8"):
        r = json.loads(line)
        prev, cur, post = r.get("prev"), r.get("current"), r.get("next")
        if cur is None or post is None:
            continue
        p_self = self_model.predict(cur)
        p_trans = model.best_next(prev, cur)
        n += 1
        y_ch = int(int(post) != int(cur))
        changes += y_ch
        hits["persistence"] += int(cur == post)
        hits["self_model"] += int(p_self == post)
        hits["transition"] += int(p_trans == post)
        if y_ch:
            ch["persistence"] += int(cur == post)
            ch["self_model"] += int(p_self == post)
            ch["transition"] += int(p_trans == post)
        self_model.update(cur, post)
        model.update(prev, cur, post)
    out = {
        "protocol": "pre_quential",
        "source": str(path),
        "n": n,
        "n_observed_changes": changes,
        "change_rate": round(changes / n, 6) if n else None,
        "top1_persistence": round(hits["persistence"] / n, 4) if n else None,
        "top1_self_model": round(hits["self_model"] / n, 4) if n else None,
        "top1_transition_model": round(hits["transition"] / n, 4) if n else None,
        "conditional_top1_self_model":
            round(ch["self_model"] / changes, 4) if changes else None,
        "conditional_top1_transition":
            round(ch["transition"] / changes, 4) if changes else None,
        "ci95_conditional_self": wilson(ch["self_model"], changes),
        "ci95_conditional_transition": wilson(ch["transition"], changes),
    }
    dest = pathlib.Path(args.out)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
