"""Narrow symbolic reasoning for the non-LLM baseline.

Covers is-a transitivity, universal rules, conditionals (forward and
contrapositive), explicit negation/contradiction, double negation, temporal
before/after transitivity, and short explanation chains. Not a general NL
reasoner.
"""
from __future__ import annotations

import re
from collections import defaultdict

from src.L5_cognition import external_lexicon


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


def _parse_time(text: str):
    m = re.match(r"^(.+?)(?:在|比)(.+?)(?:之前|以前|早)$", text)
    if m:
        return m.group(1).strip(), m.group(2).strip(), "before"
    m = re.match(r"^(.+?)(?:在|比)(.+?)(?:之后|以后|晚)$", text)
    if m:
        return m.group(2).strip(), m.group(1).strip(), "before"
    return None


_ANTONYM_CACHE = None


def _antonyms() -> set[tuple[str, str]]:
    global _ANTONYM_CACHE
    if _ANTONYM_CACHE is None:
        pairs = set()
        for a, b in external_lexicon.antonyms():
            pairs.add((a, b))
            pairs.add((b, a))
        _ANTONYM_CACHE = pairs
    return _ANTONYM_CACHE


def _is_antonym(a: str, b: str) -> bool:
    a0 = str(a).rstrip("的")
    b0 = str(b).rstrip("的")
    return (a0, b0) in _antonyms()


class ReasoningEngine:
    def __init__(self) -> None:
        self.is_a_facts: set[tuple] = set()
        self.is_a_rules: set[tuple[str, str]] = set()
        self.events: set[tuple[str, bool]] = set()
        self.rules: list[tuple[str, bool, str, bool]] = []
        self.before: set[tuple[str, str]] = set()
        self.contradictions: list[str] = []
        self.event_conf: dict[tuple[str, bool], float] = {}
        self.rule_conf: dict[tuple, float] = {}
        self.is_a_conf: dict[tuple, float] = {}
        self.hypernym_edges: dict[str, set[str]] = defaultdict(set)
        for child, parent in external_lexicon.hypernyms():
            self.hypernym_edges[child].add(parent)

    def tell(self, text: str, confidence: float = 1.0) -> None:
        conf = max(0.0, min(1.0, float(confidence)))
        for part in re.split(r"[。；;]", str(text or "")):
            part = _clean(part)
            if not part:
                continue
            before_e = set(self.events)
            before_i = set(self.is_a_facts)
            before_r = len(self.rules)
            self._tell_one(part)
            for x in self.events - before_e:
                self.event_conf[x] = conf
            for x in self.is_a_facts - before_i:
                self.is_a_conf[x] = conf
            for rule in self.rules[before_r:]:
                self.rule_conf[rule] = conf

    def _tell_one(self, part: str) -> None:
        m = re.match(r"^(.+?)在(.+?)之后(.+?)之前$", part)
        if m:
            subject, before, after = (x.strip() for x in m.groups())
            self.before.add((before, subject))
            self.before.add((subject, after))
            return
        m = re.match(r"^(.+?)在(.+?)(?:和|与)(.+?)之间$", part)
        if m:
            subject, left, right = (x.strip() for x in m.groups())
            self.before.add((left, subject))
            self.before.add((subject, right))
            return
        temporal = _parse_time(part)
        if temporal:
            self.before.add((temporal[0], temporal[1]))
            return
        m = re.match(
            r"^因为(.+?)(?:[，,]\s*(?:所以|因此)?|(?:所以|因此|就))(.+)$",
            part)
        if m:
            left, ln = _polarity(m.group(1))
            right, rn = _polarity(m.group(2))
            if left and right:
                self.rules.append((left, ln, right, rn))
            return
        m = re.match(r"^(.+?)(?:导致|引起|造成)(.+)$", part)
        if m:
            left, ln = _polarity(m.group(1))
            right, rn = _polarity(m.group(2))
            if left and right:
                self.rules.append((left, ln, right, rn))
            return
        m = re.match(r"^(?:如果|若)(.+?)(?:[，,]|那么|就|则)(.+)$", part)
        if m:
            right = re.sub(r"^(?:那么|就|则)\s*", "", m.group(2))
            left, ln = _polarity(m.group(1))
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
        if not positive:
            if (a, b) in self.is_a_facts:
                self.contradictions.append(f"{a} 是/不是 {b}")
            self.is_a_facts.add(("not", a, b))
            return
        if ("not", a, b) in self.is_a_facts:
            self.contradictions.append(f"{a} 是/不是 {b}")
        for row in list(self.is_a_facts):
            if row[0] != "not" and row[0] == a and _is_antonym(row[1], b):
                self.contradictions.append(f"{a} 是 {row[1]} / {b}")
        self.is_a_facts.add((a, b))

    def _edges(self) -> dict[str, set[str]]:
        edges = defaultdict(set)
        for row in self.is_a_facts:
            if row[0] != "not":
                edges[row[0]].add(row[1])
        for x, y in self.is_a_rules:
            edges[x].add(y)
        for x, ys in self.hypernym_edges.items():
            edges[x].update(ys)
        return edges

    def _is_a_path(self, a: str, b: str) -> list[tuple[str, str]]:
        edges = self._edges()
        queue = [[(a, nxt)] for nxt in edges.get(a, ())]
        seen = {a}
        while queue:
            path = queue.pop(0)
            last = path[-1][1]
            if last == b:
                return path
            if last in seen:
                continue
            seen.add(last)
            for nxt in edges.get(last, ()):
                if nxt not in seen:
                    queue.append(path + [(last, nxt)])
        return []

    def _ancestors(self, a: str) -> set[str]:
        edges = self._edges()
        seen, stack = set(), [a]
        while stack:
            cur = stack.pop()
            for nxt in edges.get(cur, ()):
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        return seen

    def _time_path(self, a: str, b: str) -> list[tuple[str, str]]:
        edges = defaultdict(set)
        for x, y in self.before:
            edges[x].add(y)
        queue = [[(a, nxt)] for nxt in edges.get(a, ())]
        seen = {a}
        while queue:
            path = queue.pop(0)
            last = path[-1][1]
            if last == b:
                return path
            if last in seen:
                continue
            seen.add(last)
            for nxt in edges.get(last, ()):
                if nxt not in seen:
                    queue.append(path + [(last, nxt)])
        return []

    def entails(self, text: str, _seen: set | None = None) -> bool:
        atom, neg = _polarity(text)
        if not atom:
            return False
        seen = set() if _seen is None else set(_seen)
        if atom in seen:
            return False
        seen.add(atom)
        temporal = _parse_time(atom)
        if temporal:
            return bool(self._time_path(temporal[0], temporal[1]))
        if "是" in atom and not atom.startswith(("不", "没")):
            a, b = [x.strip() for x in atom.split("是", 1)]
            if a and b:
                if neg:
                    return ("not", a, b) in self.is_a_facts
                if (a, b) in self.is_a_facts or b in self._ancestors(a):
                    return True
        if (atom, neg) in self.events:
            return True
        for cond, cneg, concl, rneg in self.rules:
            if concl == atom and rneg == neg:
                if self.entails(cond if not cneg else "不" + cond, seen):
                    return True
            if self.entails(cond if not cneg else "不" + cond, seen):
                if self.entails(concl if not rneg else "不" + concl, seen):
                    return True
        for cond, cneg, concl, rneg in self.rules:
            opposite = (not rneg)
            if self.entails(concl if not opposite else "不" + concl, seen):
                if cond == atom and cneg != neg:
                    return True
        return False

    def confidence(self, text: str) -> float:
        atom, neg = _polarity(text)
        if not atom:
            return 0.0
        if not any(neg != n for n in (False, True)
                   if self.entails(text)):
            return 0.0
        if (atom, neg) in self.event_conf:
            return float(self.event_conf[(atom, neg)])
        best = 0.0
        if "是" in atom and not atom.startswith(("不", "没")):
            a, b = [x.strip() for x in atom.split("是", 1)]
            path = self._is_a_path(a, b)
            if path:
                conf = 1.0
                for x, y in path:
                    conf *= float(self.is_a_conf.get((x, y), 0.9))
                best = max(best, conf)
        for rule in self.rules:
            cond, cneg, concl, rneg = rule
            rc = float(self.rule_conf.get(rule, 1.0))
            if concl == atom and rneg == neg and self.entails(
                    cond if not cneg else "不" + cond):
                best = max(best, self.confidence(
                    cond if not cneg else "不" + cond) * rc)
            if cond == atom and cneg != neg:
                fact = ("不" + concl) if not rneg else concl
                if self.entails(fact):
                    best = max(best, self.confidence(fact) * rc)
        return min(1.0, best) if self.entails(text) else (
            1.0 if self.entails(text) else 0.0)

    def explain(self, text: str) -> list[str]:
        atom, neg = _polarity(text)
        out: list[str] = []
        temporal = _parse_time(atom)
        if temporal:
            path = self._time_path(temporal[0], temporal[1])
            if path:
                out.append(f"已知：{temporal[0]}在{temporal[1]}之前")
                for x, y in path:
                    out.append(f"{x}在{y}之前")
                out.append(f"所以：{text}")
                return out
        if "是" in atom and not atom.startswith(("不", "没")) and not neg:
            a, b = [x.strip() for x in atom.split("是", 1)]
            path = self._is_a_path(a, b)
            if path:
                for x, y in path:
                    out.append(f"{x}是{y}")
                out.append(f"所以：{a}是{b}")
                return out
        for cond, cneg, concl, rneg in self.rules:
            if concl == atom and not neg:
                if self.entails(cond if not cneg else "不" + cond):
                    out.append(f"规则：如果{cond}那么{concl}")
                    out.append(f"事实：{cond if not cneg else '不' + cond}")
                    out.append(f"所以：{atom}")
                    return out
        # contraposition: not conclusion -> not condition
        for cond, cneg, concl, rneg in self.rules:
            if cond == atom and neg != cneg:
                fact = ("不" + concl) if not rneg else concl
                if self.entails(fact):
                    out.append(f"规则：如果{cond}那么{concl}")
                    out.append(f"事实：{fact}")
                    out.append(f"所以：{text}")
                    return out
        if any(str(atom) in item for item in self.contradictions):
            return [f"矛盾：{item}" for item in self.contradictions
                    if str(atom) in item]
        if (atom, neg) in self.events:
            return [f"已知事实：{text}"]
        return []
