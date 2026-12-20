"""Stage G: WSC internal handcrafted-feature baseline (train only)."""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = pathlib.Path(__file__).resolve().parent.parent
WSC = ROOT / "data/eval/clue/wsc"


def load(name, limit=None):
    rows = []
    with (WSC / f"{name}.json").open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            r["y"] = int(str(r["label"]).lower() == "true")
            rows.append(r)
            if limit and len(rows) >= limit:
                break
    return rows


def feats(r):
    t = r["target"]; text = r["text"]
    s1, s2 = str(t["span1_text"]), str(t["span2_text"])
    i1, i2 = int(t["span1_index"]), int(t["span2_index"])
    both = text[i1:i1 + len(s1)]
    return [
        abs(i2 - i1), i2 - i1, i1 / max(1, len(text)), int(i1 > i2),
        int(s1 == s2), int(len(s1) == len(s2)), abs(len(s1) - len(s2)),
        len(set(s1) & set(s2)) / max(1, len(set(s2))),
        int("们" in s2), int("们" in s1),
        int(s2 in "他她它他们她们它们这那其自己"),
        int(any(w in s2 for w in "她女妈姐妹") and any(w in s1 for w in "她女妈姐妹")),
        int(any(w in s2 for w in "他男爸哥弟") and any(w in s1 for w in "他男爸哥弟")),
        int(any(w in s1 for w in "他她它这那")),
        int("，" in text[min(i1, i2):max(i1, i2)] or "。" in text[min(i1, i2):max(i1, i2)]),
        int(s1 in s2 or s2 in s1), len(text), len(text[:i2]),
    ]


def main():
    tr, dev = load("train"), load("dev", 100)
    Xtr = np.asarray([feats(r) for r in tr], dtype=np.float32)
    Xdv = np.asarray([feats(r) for r in dev], dtype=np.float32)
    ytr = np.asarray([r["y"] for r in tr]); ydv = np.asarray([r["y"] for r in dev])
    for name, clf in (("logreg", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced"))),
                      ("mlp", make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(32,), max_iter=300, random_state=42)))):
        clf.fit(Xtr, ytr); p = clf.predict(Xdv)
        print(name, "WSC frozen100", int((p == ydv).sum()), "/100", flush=True)


if __name__ == "__main__":
    main()
