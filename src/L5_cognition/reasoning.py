"""Small symbolic reasoning layer for the non-LLM baseline.

It is deliberately narrow: is-a transitivity, conditional forward chaining,
contraposition, explicit contradiction, and negation parity. It is not a
general natural-language reasoner.
"""
from __future__ import annotations

import re
from collections import defaultdict


def _clean(text: str) -> str:
    return str(text or "").strip().strip("，。.!！？ ")


def _polarity(text: str) -> tuple[str, bool]:
    value = _clean(text)
    neg = False
    while value:
        if value.startswith("不是"):
            neg = not neg
            value = value[2:].strip()
        elif value[:1] in ("不", "没", "未", "别"):
            neg = not neg
            value = value[1:].strip()
        else:
            break
    if "不" in value and value[:1] != "不":
        neg = not neg
        value = value.replace("不", "", 1).strip()
    return value, neg


class ReasoningEngine:
    def __init__(self) -> None:
        self.is_a_facts: set[tuple[str, str]] = set()
        self.is_a_rules: set[tuple[str, str]] = set()
        self.events: set[tuple[str, bool]] = set()
        self.rules: list[tuple[str, bool, str, bool]] = []
        self.contradictions: list[str] = []

    def tell(self, text: str) -> None:
        for part in re.split(r"[。；;]", str(text or "")):
            part = _clean(part)
            if not part:
                continue
            self._tell_one(part)

    def _tell_one(self, part: str) -> None:
        m = re.match(r"^(?:如果|若)(.+?)(?:[，,]|那么|就|则)(.+)$", part)
        if m:
            left = m.group(1)
            right = re.sub(r"^(?:那么|就|则)\s*", "", m.group(2))
            left, ln = _polarity(left)
            right, rn = _polarity(right)
            if left and right:
                self.rules.append((left, ln, right, rn))
            return
        m = re.match(r"^(?:所有|凡是)(.+?)(?:都)?是(.+)$", part)
        if m:
            left, lneg = _polarity(m.group(1))
            right, rneg = _polarity(m.group(2))
            if left and right and not lneg and not rneg:
                self.is_a_rules.add((left, right))
            return
        if "不是" in part and not part.startswith("不是"):
            a, b = part.split("不是", 1)
            a, b = _clean(a), _clean(b)
            if a and b:
                self._add_is_a(a, b, False)
            return
        if "是" in part and not part.startswith(("不是", "不", "没")):
            a, b = part.split("是", 1)
            a, b = _clean(a), _clean(b)
            if a and b:
                self._add_is_a(a, b, True)
            return
        atom, neg = _polarity(part)
        if atom:
            self.events.add((atom, neg))

    def _add_is_a(self, a: str, b: str, positive: bool) -> None:
        key = (a, b)
        opposite = ("not", a, b)
        if not positive:
            if key in self.is_a_facts:
                self.contradictions.append(f"{a} 是/不是 {b}")
            else:
                self.is_a_facts.add(("not", a, b))
        else:
            if ("not", a, b) in self.is_a_facts:
                self.contradictions.append(f"{a} 是/不是 {b}")
            self.is_a_facts.add(key)

    def _ancestors(self, a: str) -> set[str]:
        edges = defaultdict(set)
        for x, y in list(self.is_a_facts):
            if x != "not":
                edges[x].add(y)
        for x, y in self.is_a_rules:
            edges[x].add(y)
        seen, out = set(), set()
        stack = [a]
        while stack:
            cur = stack.pop()
            for nxt in edges.get(cur, ()):
                if nxt not in seen:
                    seen.add(nxt)
                    out.add(nxt)
                    stack.append(nxt)
        return out

    def entails(self, text: str, _seen: set | None = None) -> bool:
        atom, neg = _polarity(text)
        if not atom:
            return False
        seen = set() if _seen is None else _seen
        if atom in seen:
            return False
        seen.add(atom)
        if "是" in atom and not atom.startswith(("不", "没")):
            parts = atom.split("是", 1)
            a, b = _clean(parts[0]), _clean(parts[1])
            if a and b:
                if neg:
                    return ("not", a, b) in self.is_a_facts
                if (a, b) in self.is_a_facts or b in self._ancestors(a):
                    return True
        if (atom, neg) in self.events:
            return True
        # forward chaining
        for cond, cneg, concl, rneg in self.rules:
            if concl == atom and rneg == neg:
                if self.entails(cond if not cneg else "不" + cond, seen):
                    return True
            if self.entails(cond if not cneg else "不" + cond, seen):
                if self.entails(concl if not rneg else "不" + concl, seen):
                    return True
        # contrapositive: not conclusion implies not condition
        for cond, cneg, concl, rneg in self.rules:
            opposite = (not rneg)
            if self.entails(concl if not opposite else "不" + concl, seen):
                if cond == atom and cneg != neg:
                    return True
        return False

    def explain(self, text: str) -> list[str]:
        return []
