"""OCNLI frozen-100 external NLI baseline (non-LLM, lexical overlap)."""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEV = ROOT / "data/eval/ocnli_dev.json"
NEG = set("不没未别无勿莫")


def _norm(s: str) -> str:
    return re.sub(r"[^\w\u4e00-\u9fff]", "", str(s or ""))


def _tokens(s: str) -> set[str]:
    x = _norm(s)
    return {x[i:i + 2] for i in range(len(x) - 1)} or set(x)


def predict(s1: str, s2: str) -> str:
    a, b = _tokens(s1), _tokens(s2)
    if not b:
        return "neutral"
    overlap = len(a & b) / len(b)
    neg1 = bool(set(_norm(s1)) & NEG)
    neg2 = bool(set(_norm(s2)) & NEG)
    if neg1 != neg2 and overlap >= 0.6:
        return "contradiction"
    if overlap >= 0.7:
        return "entailment"
    return "neutral"


def run(limit: int = 100) -> dict:
    rows = []
    with DEV.open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            rows.append(json.loads(line))
            if len(rows) >= limit:
                break
    result = []
    for row in rows:
        pred = predict(row["sentence1"], row["sentence2"])
        result.append({"id": row.get("id"), "gold": row["label"],
                       "pred": pred, "ok": pred == row["label"]})
    return {"total": len(result), "pass": sum(1 for x in result if x["ok"]),
            "rows": result}


def main() -> int:
    r = run(100)
    print(f"ocnli frozen100: {r['pass']}/{r['total']} = {r['pass']/r['total']:.1%}")
    from collections import Counter
    print(Counter(x["gold"] for x in r["rows"]))
    print(Counter(x["pred"] for x in r["rows"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
