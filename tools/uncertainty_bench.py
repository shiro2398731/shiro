"""Uncertainty baseline tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.reasoning import ReasoningEngine  # noqa: E402


def run() -> dict:
    cases = []
    e = ReasoningEngine()
    e.tell("下雨", 0.8)
    e.tell("如果下雨，那么地面湿", 0.7)
    cases.append(("forward_confidence",
                  abs(e.confidence("地面湿") - 0.56) < 1e-6))
    e = ReasoningEngine()
    e.tell("地面湿", 0.6)
    cases.append(("direct_confidence",
                  abs(e.confidence("地面湿") - 0.6) < 1e-6))
    e = ReasoningEngine()
    e.tell("如果下雨，那么地面湿", 0.7)
    e.tell("地面不湿", 0.9)
    cases.append(("contra_confidence",
                  abs(e.confidence("没下雨") - 0.63) < 1e-6))
    return {"total": len(cases), "pass": sum(1 for _, ok in cases if ok),
            "cases": cases}


if __name__ == "__main__":
    r = run()
    print(f"uncertainty: {r['pass']}/{r['total']}")
    for n, ok in r["cases"]:
        print(n, "PASS" if ok else "FAIL")
