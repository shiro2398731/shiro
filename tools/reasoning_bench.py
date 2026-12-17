"""Reasoning baseline (non-LLM symbolic engine)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.reasoning import ReasoningEngine  # noqa: E402


def run() -> dict:
    cases = []
    e = ReasoningEngine()
    e.tell("小明是学生。学生是人。人是动物。")
    cases.append(("transitive", e.entails("小明是动物")))
    e = ReasoningEngine()
    e.tell("所有鸟都是动物。麻雀是鸟。")
    cases.append(("universal", e.entails("麻雀是动物")))
    e = ReasoningEngine()
    e.tell("如果下雨，那么地面湿。下雨。")
    cases.append(("modus_ponens", e.entails("地面湿")))
    e = ReasoningEngine()
    e.tell("如果下雨，那么地面湿。地面不湿。")
    cases.append(("contrapositive", e.entails("没下雨")))
    e = ReasoningEngine()
    e.tell("小明是人。小明不是人。")
    cases.append(("contradiction", bool(e.contradictions)))
    e = ReasoningEngine()
    e.tell("不是不喜欢。")
    cases.append(("double_negation", e.entails("喜欢")))
    e = ReasoningEngine()
    e.tell("水是热的。")
    e.tell("水是冷的。")
    cases.append(("antonym_contradiction", bool(e.contradictions)))
    e = ReasoningEngine()
    e.tell("早餐在午餐之前。午餐在晚餐之前。")
    cases.append(("time_transitive", e.entails("早餐在晚餐之前")))
    e = ReasoningEngine()
    e.tell("小明是学生。学生是人。")
    cases.append(("explanation", len(e.explain("小明是人")) >= 3))
    e = ReasoningEngine()
    e.tell("如果下雨，那么地面湿。地面不湿。")
    cases.append(("explain_contrapositive",
                  len(e.explain("没下雨")) >= 3))
    e = ReasoningEngine()
    cases.append(("external_hypernym", e.entails("苹果是水果")))
    e = ReasoningEngine()
    e.tell("因为下雨，所以地面湿。下雨。")
    cases.append(("causal_rule", e.entails("地面湿")))
    e = ReasoningEngine()
    e.tell("午餐在早餐和晚餐之间。")
    cases.append(("time_interval", e.entails("午餐在晚餐之前")))
    e = ReasoningEngine()
    e.tell("如果下雨，那么地面湿。如果地面湿，那么路滑。下雨。")
    cases.append(("condition_chain", e.entails("路滑")))
    passed = sum(1 for _, ok in cases if ok)
    return {"total": len(cases), "pass": passed, "cases": cases}


def main() -> int:
    r = run()
    print(f"reasoning: {r['pass']}/{r['total']}")
    for name, ok in r["cases"]:
        print(f"{name}: {'PASS' if ok else 'FAIL'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
