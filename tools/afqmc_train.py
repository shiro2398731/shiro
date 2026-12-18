"""AFQMC: internal hashed-char classifier; frozen dev first100."""
from __future__ import annotations

import json
import pathlib
import random
import sys
import zlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
AFQMC = ROOT / "data/eval/clue/afqmc"
DIM = 32768


def read(name, limit):
    rows = []
    with (AFQMC / f"{name}.json").open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            if "label" in r:
                rows.append((r["sentence1"], r["sentence2"], int(r["label"])))
            if len(rows) >= limit:
                break
    return rows


def grams(s):
    s = str(s).strip()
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
    keys.add("ov:" + str(int(10 * len(ga & gb) / max(1, len(gb)))))
    keys.add("len:" + str(int(5 * len(str(b)) / max(1, len(str(a))))))
    return [zlib.crc32(k.encode("utf-8")) % DIM for k in keys]


def train(rows, epochs=4, lr=0.1):
    W = np.zeros(DIM, dtype=np.float32)
    b = np.float32(0.0)
    rng = random.Random(42)
    for _ in range(epochs):
        rng.shuffle(rows)
        for a, bb, y in rows:
            ids = features(a, bb)
            z = float(W[ids].sum() + b)
            p = 1.0 / (1.0 + np.exp(-max(-20, min(20, z))))
            g = np.float32(p - y)
            W[ids] -= lr * g
            b -= np.float32(lr * g)
    return W, b


def predict(W, b, rows):
    out = []
    for a, bb, _ in rows:
        ids = features(a, bb)
        out.append(1 if float(W[ids].sum() + b) > 0 else 0)
    return out


def main():
    tr = read("train", 50000)
    dev = read("dev", 100)
    print("rows", len(tr), len(dev), flush=True)
    W, b = train(tr)
    pred = predict(W, b, dev)
    ok = sum(p == y for p, (_, _, y) in zip(pred, dev))
    print(f"AFQMC internal frozen dev100: {ok}/100 = {ok/100:.1%}")


if __name__ == "__main__":
    main()
