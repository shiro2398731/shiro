"""Stage B primer: sequential learning / forgetting benchmark on two real tasks.

Same internal hashed-char logistic model learned on A (LCQMC) then B (AFQMC).
No external LLM or task heads; frozen dev slices are audit only.
"""
from __future__ import annotations

import json
import pathlib
import random
import sys
import zlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIM = 16384


def lcqmc(split, limit):
    path = ROOT / "data/eval/lcqmc" / f"{split}.txt"
    out = []
    with path.open(encoding="utf-8") as fh:
        next(fh, None)
        for line in fh:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 3:
                out.append((p[0], p[1], int(p[2])))
                if len(out) >= limit:
                    break
    return out


def afqmc(split, limit):
    path = ROOT / "data/eval/clue/afqmc" / f"{split}.json"
    out = []
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            if "label" in r:
                out.append((r["sentence1"], r["sentence2"], int(r["label"])))
                if len(out) >= limit:
                    break
    return out


def grams(s):
    s = str(s).strip()
    return {s[i:i + n] for n in (1, 2, 3) for i in range(len(s) - n + 1)}


def feat(a, b):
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


def train(rows, W=None, b=None, epochs=2, lr=0.08):
    W = np.zeros(DIM, dtype=np.float32) if W is None else W
    b = np.float32(0.0) if b is None else b
    rng = random.Random(42)
    for _ in range(epochs):
        rng.shuffle(rows)
        for a, bb, y in rows:
            ids = feat(a, bb)
            z = float(W[ids].sum() + b)
            p = 1.0 / (1.0 + np.exp(-max(-20, min(20, z))))
            g = np.float32(p - y)
            W[ids] -= lr * g
            b -= np.float32(lr * g)
    return W, b


def acc(rows, W, b):
    ok = sum((1 if float(W[feat(a, bb)].sum() + b) > 0 else 0) == y
             for a, bb, y in rows)
    return ok / len(rows)


def main():
    A_tr = lcqmc("train", 3000)
    A_dev = lcqmc("dev", 1000)
    B_tr = afqmc("train", 3000)
    B_dev = afqmc("dev", 1000)
    print("A0", acc(A_dev, *train(A_tr)), "B0", acc(B_dev, *train(B_tr)), flush=True)
    W, b = train(A_tr, epochs=3)
    a_before = acc(A_dev, W, b)
    print(f"after A: A={a_before:.3f} B={acc(B_dev, W, b):.3f}", flush=True)
    W2, b2 = train(B_tr, W.copy(), b, epochs=3)
    a_after = acc(A_dev, W2, b2)
    print(f"after B: A={a_after:.3f} B={acc(B_dev, W2, b2):.3f} forgetting={a_before-a_after:.3f}", flush=True)
    for n in (500, 1000, 2000, 3000):
        Wn, bn = train(lcqmc("train", n), epochs=2)
        print(f"sample efficiency A n={n} acc={acc(A_dev, Wn, bn):.3f}", flush=True)


if __name__ == "__main__":
    main()
