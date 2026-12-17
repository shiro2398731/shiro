"""Frozen open-domain NLU evaluation (no LLM; no tuning on this file)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.framework.dialogue import DialogueMemory  # noqa: E402
from src.L5_cognition.reasoning import ReasoningEngine  # noqa: E402
from src.L5_cognition.word_senses import resolve  # noqa: E402

DATASET = ROOT / "tests/frozen/nlu_v1.json"


def _ok(case: dict) -> bool:
    cat = case["category"]
    if cat in ("paraphrase", "negation"):
        return DialogueMemory._related_text(case["a"], case["b"]) is case["expected"]
    if cat == "coreference":
        mem = DialogueMemory()
        out = mem.resolve_reference(case["text"])
        return case["expected"] in out and case["pronoun"] not in out
    if cat == "correction":
        mem = DialogueMemory()
        mem.observe_statement(case["statement"])
        return (mem.apply_correction(case["correction"])
                and case["expected"] in mem.semantic_memory.get("last_statement", ""))
    if cat == "followup":
        mem = DialogueMemory()
        mem.observe_statement(case["statement"])
        mem.resolve_reference(case["statement"])
        return case["expected"] in mem.answer_followup(case["question"])
    if cat == "retention":
        mem = DialogueMemory()
        for statement in case["statements"]:
            mem.observe_statement(statement)
            mem.resolve_reference(statement)
        return case["expected"] in mem.answer_followup(case["question"])
    if cat in ("transitive", "conditional", "time", "causal"):
        eng = ReasoningEngine()
        for premise in case["premises"]:
            eng.tell(premise)
        return eng.entails(case["query"]) is case["expected"]
    if cat == "wsd":
        synset, _score, _lemmas = resolve(case["word"], case["context"])
        return synset in case["expected"]
    raise ValueError(cat)


def run() -> dict:
    data = json.loads(DATASET.read_text(encoding="utf-8"))
    stats: dict[str, list[int]] = {}
    rows = []
    for case in data["cases"]:
        ok = _ok(case)
        cat = case["category"]
        stats.setdefault(cat, [0, 0])
        stats[cat][0] += int(ok)
        stats[cat][1] += 1
        rows.append({"id": case["id"], "category": cat, "ok": ok})
    total = sum(v[1] for v in stats.values())
    passed = sum(v[0] for v in stats.values())
    return {"version": data["version"], "total": total, "pass": passed,
            "rate": passed / total, "categories": stats, "rows": rows}


def main() -> int:
    r = run()
    print(f"frozen {r['version']}: {r['pass']}/{r['total']} = {r['rate']:.1%}")
    low = []
    for cat, (ok, n) in sorted(r["categories"].items()):
        rate = ok / n
        print(f"{cat}: {ok}/{n} = {rate:.0%}")
        if rate < 0.6:
            low.append(cat)
    if r["rate"] < 0.8 or low:
        print("FAIL: below overall 80% or a category below 60%:", low)
    else:
        print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
