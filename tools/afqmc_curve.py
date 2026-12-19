"""Stage E: AFQMC internal hashed-char learning curve + error analysis.

Curves use train subsets and dev101-1100 only. Frozen dev100 is audited once
at the end (never used to choose the curve point).
"""
from __future__ import annotations

import collections
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.afqmc_train import read, train, predict  # noqa: E402


def main():
    tr = read("train", 60000)
    dev = read("dev", 1100)
    val = dev[100:1100]
    frozen = dev[:100]
    print("rows", len(tr), len(val), len(frozen), flush=True)
    best = None
    for n in (500, 1000, 2000, 5000, 10000, 20000, len(tr)):
        W, b = train(tr[:n])
        p = predict(W, b, val)
        ok = sum(a == y for a, (_, _, y) in zip(p, val))
        acc = ok / len(val)
        print(f"curve n={n} val={ok}/{len(val)}={acc:.1%}", flush=True)
        if best is None or acc > best[0]:
            best = (acc, n, W, b)
    acc, n, W, b = best
    pv = predict(W, b, val)
    pf = predict(W, b, frozen)
    print(f"best n={n} val={acc:.1%} frozen100={sum(a==y for a,(_,_,y) in zip(pf,frozen))}/100", flush=True)
    # error analysis on validation
    cm = collections.Counter()
    cats = collections.Counter()
    for (a, bb, y), p in zip(val, pv):
        if p == y:
            continue
        cm[(y, p)] += 1
        if any(neg in bb for neg in "不没未别无"):
            cats["negation"] += 1
        if any(ch.isdigit() for ch in a + bb):
            cats["numbers"] += 1
        if abs(len(str(a)) - len(str(bb))) > max(4, len(str(a)) // 2):
            cats["length_diff"] += 1
        if len(set(a) & set(bb)) <= 2:
            cats["low_overlap"] += 1
    print("confusion(y,pred)", dict(cm), flush=True)
    print("error_categories", dict(cats), "total_errors", sum(cm.values()), flush=True)


if __name__ == "__main__":
    main()
