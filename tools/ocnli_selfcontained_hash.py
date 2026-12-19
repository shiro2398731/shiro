"""Stronger self-contained OCNLI student: hashed char/rule features, no encoder."""
from __future__ import annotations

import json
import pathlib
import random
import sys
import zlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIM = 32768
LABELS = {"entailment": 0, "neutral": 1, "contradiction": 2}
NEG = set("不没未别无勿莫")


def load(path, limit=None):
    rows = []
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("label") in LABELS:
                rows.append((r["sentence1"], r["sentence2"], LABELS[r["label"]]))
                if limit and len(rows) >= limit:
                    break
    return rows


def grams(s):
    s = "".join(ch for ch in str(s) if ch.isalnum() or "\u4e00" <= ch <= "\u9fff")
    return {s[i:i + 2] for i in range(len(s) - 1)} | set(s)


def feats(a, b):
    ga, gb = grams(a), grams(b)
    keys = set()
    for g in ga:
        keys.add("a:" + g)
    for g in gb:
        keys.add("b:" + g)
    keys.add("only:" + str(len(gb - ga) > 0))
    keys.add("both:" + str(int(10 * len(ga & gb) / max(1, len(gb)))))
    keys.add("len:" + str(int(10 * len(str(b)) / max(1, len(str(a))))))
    neg1 = bool(set(str(a)) & NEG)
    neg2 = bool(set(str(b)) & NEG)
    keys.add("neg:" + f"{neg1}{neg2}")
    keys.add("num:" + str(set(ch for ch in str(a) if ch.isdigit()) == set(ch for ch in str(b) if ch.isdigit())))
    return [zlib.crc32(k.encode("utf-8")) % DIM for k in keys]


def train(rows, epochs=6, lr=0.05):
    W = np.zeros((3, DIM), dtype=np.float32)
    b = np.zeros(3, dtype=np.float32)
    rng = random.Random(42)
    for ep in range(epochs):
        rng.shuffle(rows)
        for a, bb, y in rows:
            ids = feats(a, bb)
            scores = W[:, ids].sum(axis=1) + b
            scores -= scores.max()
            p = np.exp(scores); p /= p.sum()
            p[y] -= 1.0
            for i in range(3):
                W[i, ids] -= lr * p[i]
                b[i] -= lr * p[i]
        print("epoch", ep + 1, flush=True)
    return W, b


def predict(rows, W, b):
    out = []
    for a, bb, _ in rows:
        ids = feats(a, bb)
        out.append(int(np.argmax(W[:, ids].sum(axis=1) + b)))
    return out


def main():
    tr = load(ROOT / "data/eval/ocnli_train.json")
    dev = load(ROOT / "data/eval/ocnli_dev.json", 1100)
    W, b = train(tr)
    for name, rows in (("dev101-1100", dev[100:1100]), ("frozen100", dev[:100])):
        p = predict(rows, W, b)
        ok = sum(int(x == y) for x, (_, _, y) in zip(p, rows))
        print(f"OCNLI hash student {name}: {ok}/{len(rows)} = {ok/len(rows):.1%}", flush=True)


if __name__ == "__main__":
    main()
