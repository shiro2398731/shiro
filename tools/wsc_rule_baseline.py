"""Stage G: WSC non-training baselines (majority + identical-span rule)."""
from __future__ import annotations

import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
WSC = ROOT / "data/eval/clue/wsc"


def load(name, limit=None):
    rows = []
    with (WSC / f"{name}.json").open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            if "label" in r:
                rows.append(r)
                if limit and len(rows) >= limit:
                    break
    return rows


def main():
    tr = load("train")
    dev = load("dev", 100)
    cnt = collections.Counter(str(r["label"]).lower() for r in tr)
    majority = cnt.most_common(1)[0][0]
    ok = sum(str(r["label"]).lower() == majority for r in dev)
    print("train labels", dict(cnt), "majority", majority, "frozen100", ok)
    ok2 = sum(str(r["label"]).lower() == str(r["target"]["span1_text"] == r["target"]["span2_text"]).lower() for r in dev)
    print("identical-span rule frozen100", ok2)


if __name__ == "__main__":
    main()
