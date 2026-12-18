"""LCQMC paraphrase task: frozen test100 + internal hashed linear classifier."""
from __future__ import annotations

import collections
import pathlib
import random
import sys
import zlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data/eval/lcqmc"
DIM = 32768


def read(path, limit=None):
    rows = []
    with path.open(encoding="utf-8") as fh:
        next(fh, None)
        for line in fh:
            p = line.rstrip("\n").split("\t")
            if len(p) < 3:
                continue
            rows.append((p[0], p[1], int(p[2])))
            if limit and len(rows) >= limit:
                break
    return rows


def grams(s):
    s = s.strip()
    return {s[i:i + n] for n in (1, 2, 3) for i in range(len(s) - n + 1)}


def features(a, b):
    ga, gb = grams(a), grams(b)
    keys = set()
    for g in ga:
        keys.add("a:" + g)
    for g in gb:
        keys.add("b:" + g)
    for g in gb - ga:
        keys.add("only:" + g)
    for g in ga & gb:
        keys.add("both:" + g)
    overlap = len(ga & gb) / max(1, len(gb))
    keys.add("ov:" + str(int(10 * overlap)))
    keys.add("len:" + str(int(5 * len(b) / max(1, len(a)))))
    return [zlib.crc32(k.encode("utf-8")) % DIM for k in keys]


def train(rows, epochs=4, lr=0.1):
    W = np.zeros(DIM, dtype=np.float32)
    b = np.float32(0.0)
    rng = random.Random(42)
    for ep in range(epochs):
        rng.shuffle(rows)
        for a, bb, y in rows:
            ids = features(a, bb)
            z = float(W[ids].sum() + b)
            p = 1.0 / (1.0 + np.exp(-max(-20, min(20, z))))
            g = np.float32(p - y)
            W[ids] -= lr * g
            b -= np.float32(lr * g)
        print("epoch", ep + 1, flush=True)
    return W, b


def predict(W, b, rows):
    out = []
    for a, bb, _ in rows:
        ids = features(a, bb)
        out.append(1 if float(W[ids].sum() + b) > 0 else 0)
    return out


def main():
    train_rows = read(DATA / "train.txt", 60000)
    dev_rows = read(DATA / "dev.txt", 1000)
    frozen = read(DATA / "test.txt", 100)
    print("rows", len(train_rows), len(dev_rows), len(frozen), flush=True)
    W, b = train(train_rows)
    for name, rows in (("dev1000", dev_rows), ("frozen_test100", frozen)):
        pred = predict(W, b, rows)
        ok = sum(p == y for p, (_, _, y) in zip(pred, rows))
        print(f"{name}: {ok}/{len(rows)} = {ok/len(rows):.1%}", flush=True)


if __name__ == "__main__":
    main()
