"""AFQMC: validation-only threshold sweep for internal hashed-char head."""
from __future__ import annotations

import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.afqmc_train import read, train  # noqa: E402


def scores(W, b, rows):
    out = []
    for a, bb, _ in rows:
        from tools.afqmc_train import features
        ids = features(a, bb)
        out.append(float(W[ids].sum() + b))
    return np.asarray(out)


def main():
    tr = read("train", 10000)
    dev = read("dev", 1100)
    val, frozen = dev[100:1100], dev[:100]
    print("train labels", {v: sum(1 for r in tr if r[2] == v) for v in (0, 1)}, flush=True)
    W, b = train(tr)
    sv = scores(W, b, val)
    yv = np.asarray([r[2] for r in val])
    best = (-1, 0.0)
    for th in np.linspace(-2, 2, 41):
        acc = float(((sv > th).astype(int) == yv).mean())
        if acc > best[0]:
            best = (acc, float(th))
    print(f"best val acc={best[0]:.1%} threshold={best[1]:.2f}", flush=True)
    sf = scores(W, b, frozen)
    yf = np.asarray([r[2] for r in frozen])
    for name, th in (("default0", 0.0), ("val_best", best[1])):
        print(name, "frozen100", int(((sf > th).astype(int) == yf).sum()), "/100", flush=True)


if __name__ == "__main__":
    main()
