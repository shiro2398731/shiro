"""Non-LLM OCNLI classifier: char n-gram pair features + hashed logistic regression.

No transformer, no pretrained language model. Train on train.json; evaluate
on the frozen first 100 dev rows only after training.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys
import zlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition import external_lexicon as lex  # noqa: E402
TRAIN = ROOT / "data/eval/ocnli_train.json"
DEV = ROOT / "data/eval/ocnli_dev.json"
MODEL = ROOT / "data/eval/nli_linear.npz"
LABELS = ("entailment", "neutral", "contradiction")
LABEL2ID = {x: i for i, x in enumerate(LABELS)}
DIM = 32768
NEG = set("不没未别无勿莫")


def norm(s: str) -> str:
    return "".join(ch for ch in str(s or "")
                   if ch.isalnum() or "\u4e00" <= ch <= "\u9fff")


def grams(s: str) -> set[str]:
    s = norm(s)
    return {s[i:i + 2] for i in range(len(s) - 1)} | set(s)


def _ngrams(text: str) -> set[str]:
    s = norm(text)
    out = set()
    for n in (2, 3, 4):
        out.update(s[i:i + n] for i in range(len(s) - n + 1))
    return out


_TERM_GROUPS: dict[str, set[int]] | None = None
_HYPER: dict[str, set[str]] | None = None
_ANT: dict[str, set[str]] | None = None


def _semantic_tables():
    global _TERM_GROUPS, _HYPER, _ANT
    if _TERM_GROUPS is None:
        _TERM_GROUPS = {}
        for gid, group in enumerate(lex.load_groups()):
            multi = [w for w in group if len(w) >= 2]
            single = [w for w in group if len(w) == 1
                      and any(w in m for m in multi)]
            for w in multi + single:
                _TERM_GROUPS.setdefault(w, set()).add(gid)
        _HYPER = {}
        for child, parent in lex.hypernyms():
            _HYPER.setdefault(child, set()).add(parent)
        _ANT = {}
        for a, b in lex.antonyms():
            _ANT.setdefault(a, set()).add(b)
            _ANT.setdefault(b, set()).add(a)
    return _TERM_GROUPS, _HYPER, _ANT


def _semantic_keys(s1: str, s2: str) -> set[str]:
    tg, hy, ant = _semantic_tables()
    t1, t2 = _ngrams(s1), _ngrams(s2)
    g1, g2 = set(), set()
    for t in t1:
        g1.update(tg.get(t, ()))
    for t in t2:
        g2.update(tg.get(t, ()))
    keys = {
        "syn_cover_s2:" + str(int(10 * len(g1 & g2) / max(1, len(g2)))),
        "syn_cross:" + str(bool(g1 & g2)),
    }
    hyper_hit = 0
    for t in t1:
        for parent in hy.get(t, ()):
            if parent in s2:
                hyper_hit += 1
    keys.add("hyper_s1_to_s2:" + str(min(5, hyper_hit)))
    ant_hit = 0
    for t in t1:
        if any(x in s2 for x in ant.get(t, ())):
            ant_hit += 1
    keys.add("ant_cross:" + str(min(5, ant_hit)))
    return keys


def features(s1: str, s2: str) -> list[int]:
    g1, g2 = grams(s1), grams(s2)
    keys = set()
    keys.update(_semantic_keys(s1, s2))
    for t in g1:
        keys.add("a:" + t)
    for t in g2:
        keys.add("b:" + t)
    for t in g2 - g1:
        keys.add("only:" + t)
    for t in g1 & g2:
        keys.add("both:" + t)
    n1, n2 = norm(s1), norm(s2)
    keys.add("neg1:" + str(bool(set(n1) & NEG)))
    keys.add("neg2:" + str(bool(set(n2) & NEG)))
    keys.add("negxor:" + str(bool(set(n1) & NEG) != bool(set(n2) & NEG)))
    keys.add("len:" + str(int(10 * len(n2) / max(1, len(n1)))))
    overlap = len(g1 & g2) / max(1, len(g2))
    keys.add("overlap:" + str(int(overlap * 10)))
    nums1 = set(ch for ch in n1 if ch.isdigit())
    nums2 = set(ch for ch in n2 if ch.isdigit())
    keys.add("numeq:" + str(nums1 == nums2))
    return [zlib.crc32(k.encode("utf-8")) % DIM for k in keys]


def load_jsonl(path: pathlib.Path, limit: int | None = None):
    rows = []
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rows.append(json.loads(line))
                if limit and len(rows) >= limit:
                    break
    return rows


def train(epochs: int = 6, lr: float = 0.08):
    rows = load_jsonl(TRAIN)
    rng = np.random.default_rng(42)
    W = np.zeros((3, DIM), dtype=np.float32)
    b = np.zeros(3, dtype=np.float32)
    for ep in range(epochs):
        rng.shuffle(rows)
        for row in rows:
            gold = row.get("label")
            if gold not in LABEL2ID:
                continue
            ids = features(row["sentence1"], row["sentence2"])
            scores = W[:, ids].sum(axis=1) + b
            scores -= scores.max()
            probs = np.exp(scores)
            probs /= probs.sum()
            probs[LABEL2ID[gold]] -= 1.0
            for i in range(3):
                W[i, ids] -= lr * probs[i]
                b[i] -= lr * probs[i]
        print(f"epoch {ep + 1}/{epochs}", flush=True)
    MODEL.parent.mkdir(parents=True, exist_ok=True)
    np.savez(MODEL, W=W, b=b)


def predict(row, W, b):
    ids = features(row["sentence1"], row["sentence2"])
    return LABELS[int(np.argmax(W[:, ids].sum(axis=1) + b))]


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--train":
        train()
    if not MODEL.exists():
        print("no model")
        return
    data = np.load(MODEL)
    rows = load_jsonl(DEV, 1100)
    dev = rows[100:1100]
    preds = [predict(r, data["W"], data["b"]) for r in dev]
    valid = [(r, p) for r, p in zip(dev, preds) if r.get("label") in LABEL2ID]
    correct = sum(1 for r, p in valid if r["label"] == p)
    print(f"dev101-1100: {correct}/{len(valid)} = {correct/len(valid):.1%}")
    rows = rows[:100]
    preds = [predict(r, data["W"], data["b"]) for r in rows]
    valid = [(r, p) for r, p in zip(rows, preds) if r.get("label") in LABEL2ID]
    correct = sum(1 for r, p in valid if r["label"] == p)
    print(f"ocnli frozen100: {correct}/{len(rows)} = {correct/len(rows):.1%}")
    print(f"valid {len(valid)}: {correct}/{len(valid)} = {correct/len(valid):.1%}")


if __name__ == "__main__":
    main()
