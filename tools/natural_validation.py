"""Out-of-sample natural-policy validation (2026-12-06).

Train on the original 100-seed collection; freeze models; evaluate on a new
100-seed collection. No model updates on the test rows.
"""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os = __import__("os")
os.chdir(ROOT)

from tools.natural_conditional_c import (  # noqa: E402
    _summary, eval_frozen, fit_models,
)

TRAIN = pathlib.Path("data/exp/natural_transitions_pilot.jsonl")
TEST = pathlib.Path("data/exp/natural_validation_transitions.jsonl")


def _load(path):
    rows = []
    for line in path.open(encoding="utf-8"):
        r = json.loads(line)
        rows.append((r.get("prev"), r.get("current"), r.get("next")))
    return rows


def main() -> int:
    train = _load(TRAIN)
    test = _load(TEST)
    model = fit_models(train)
    n, changes, hits, ch = eval_frozen(model, test)
    out = {
        "protocol": "frozen_out_of_sample_natural_validation",
        "train": str(TRAIN),
        "test": str(TEST),
        "n_train": len(train),
        "n_test": n,
        "summary": _summary(n, changes, hits, ch),
    }
    dest = pathlib.Path("data/exp/natural_validation_result.json")
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
