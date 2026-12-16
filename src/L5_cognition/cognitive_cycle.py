"""Minimal cognitive cycle over information-processing actions (2026-12-09).

This is not a prompt pipeline and not a reply generator. Observations enter
working memory; the cycle selects a mental action from the current workspace
and learns from the resulting change in uncertainty. EXPRESS is intentionally
unavailable until a learned expression mechanism exists; silence is valid.

Standard terms: working memory, global workspace, mental action, action
selection, uncertainty, episodic memory, metacognition (monitoring only).
"""
from __future__ import annotations

import copy
import json
import math
import random
import time
from enum import IntEnum
from pathlib import Path

from .action_values import ActionValues
from .coalition import CoalitionWorkspace, ContentNode
from .working_memory import WorkingMemory
from .operators import ACTION_TO_CLASS, CLASS_LABELS
from src.L6_expression.learned import LanguageLearner, tokens as _tokens


class MentalAction(IntEnum):
    ATTEND = 0
    ENCODE = 1
    RETRIEVE = 2
    APPRAISE = 3
    SIMULATE = 4
    INHIBIT = 5
    MONITOR = 6
    EXPRESS = 7
    RECONCILE = 8


NAMES = {
    MentalAction.ATTEND: "attend",
    MentalAction.ENCODE: "encode",
    MentalAction.RETRIEVE: "retrieve",
    MentalAction.APPRAISE: "appraise",
    MentalAction.SIMULATE: "simulate",
    MentalAction.INHIBIT: "inhibit",
    MentalAction.MONITOR: "monitor",
    MentalAction.EXPRESS: "express",
    MentalAction.RECONCILE: "reconcile",
}


class CognitiveCycle:
    """A minimal, optional cognitive layer; it never renders text."""

    def __init__(self, capacity: int = 16, seed: int = 0,
                 enable_express: bool = False,
                 action_cost: float = 0.01,
                 temperature: float = 0.25,
                 express_refractory: int = 40,
                 express_cooldown_s: float = 12.0,
                 express_requires_concern: bool = True,
                 concern_capacity: int = 16,
                 concern_habituation_hits: int = 12):
        self.wm = WorkingMemory(capacity=capacity)
        self.workspace = CoalitionWorkspace()
        self.language = LanguageLearner()
        self.action_cost = float(action_cost)
        self.temperature = float(temperature)
        self.express_refractory = int(express_refractory)
        self.express_cooldown_s = float(express_cooldown_s)
        self.express_requires_concern = bool(express_requires_concern)
        self.concern_capacity = int(concern_capacity)
        self.concern_habituation_hits = int(concern_habituation_hits)
        self.last_express_step = -10**9
        self.last_express_time = -10**9
        self.values = ActionValues(
            [MentalAction.ATTEND, MentalAction.ENCODE, MentalAction.RETRIEVE,
             MentalAction.APPRAISE, MentalAction.SIMULATE, MentalAction.INHIBIT,
             MentalAction.MONITOR, MentalAction.RECONCILE],
            alpha=0.2, explore=0.2)
        self.episodes: dict[str, dict] = {}
        self.step_count = 0
        self.rng = random.Random(seed)
        self.enable_express = bool(enable_express)
        self.last_action: MentalAction | None = None
        self.last_output = None
        self.last_broadcast = None
        self.last_monitor = None
        self.concerns: dict[str, dict] = {}
        self.self_model: dict = {}

    # ----- persistence: a lifeform's cognition does not reset on restart -----

    def to_dict(self) -> dict:
        wm_rows = []
        for item in self._items():
            content = item.content
            try:
                json.dumps(content)
            except (TypeError, ValueError):
                content = str(content)
            wm_rows.append({
                "key": item.key, "content": content,
                "activation": float(item.activation),
                "tags": list(item.tags), "born": int(item.born),
                "last": int(item.last), "hits": int(item.hits),
            })
        episodes = {}
        for key, row in self.episodes.items():
            content = row.get("content")
            try:
                json.dumps(content)
            except (TypeError, ValueError):
                content = str(content)
            episodes[key] = {"content": content,
                             "hits": int(row.get("hits", 0)),
                             "tags": list(row.get("tags", ()))}
        elapsed = max(0.0, time.monotonic() - float(self.last_express_time))
        return {
            "step_count": int(self.step_count),
            "wm": wm_rows,
            "episodes": episodes,
            "language": self.language.to_dict(),
            "values": self.values.to_dict(),
            "last_express_step": int(self.last_express_step),
            "express_elapsed_s": elapsed,
            "last_action": (None if self.last_action is None
                            else int(self.last_action)),
            "concerns": dict(self.concerns),
            "self_model": dict(self.self_model),
        }

    @classmethod
    def from_dict(cls, data: dict, capacity: int = 16,
                  enable_express: bool = False,
                  action_cost: float = 0.01,
                  temperature: float = 0.25,
                  express_refractory: int = 40,
                  express_cooldown_s: float = 12.0,
                  express_requires_concern: bool = True,
                  concern_capacity: int = 16,
                  concern_habituation_hits: int = 12) -> "CognitiveCycle":
        obj = cls(capacity=capacity, enable_express=enable_express,
                  action_cost=action_cost, temperature=temperature,
                  express_refractory=express_refractory,
                  express_cooldown_s=express_cooldown_s,
                  express_requires_concern=express_requires_concern,
                  concern_capacity=concern_capacity,
                  concern_habituation_hits=concern_habituation_hits)
        obj.step_count = int(data.get("step_count", 0))
        for row in data.get("wm") or []:
            item = obj.wm.add(
                str(row.get("key", "")), row.get("content"),
                float(row.get("activation", 0.0)),
                tuple(row.get("tags") or ()),
                int(row.get("born", 0)))
            item.last = int(row.get("last", item.last))
            item.hits = int(row.get("hits", item.hits))
        obj.episodes = dict(data.get("episodes") or {})
        obj.language = LanguageLearner.from_dict(data.get("language") or {})
        try:
            from .action_values import ActionValues
            obj.values = ActionValues.from_dict(data.get("values") or {})
        except (TypeError, ValueError):
            pass
        obj.last_express_step = int(data.get("last_express_step", -10**9))
        elapsed = float(data.get("express_elapsed_s", 10**9))
        obj.last_express_time = time.monotonic() - elapsed
        last_action = data.get("last_action")
        obj.last_action = None if last_action is None else MentalAction(int(last_action))
        obj.concerns = dict(data.get("concerns") or {})
        obj._trim_concerns()
        obj.self_model = dict(data.get("self_model") or {})
        return obj

    def save(self, path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(self.to_dict(), ensure_ascii=False),
                       encoding="utf-8")
        tmp.replace(path)

    @classmethod
    def load(cls, path, **kwargs) -> "CognitiveCycle | None":
        path = Path(path)
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return cls.from_dict(data, **kwargs)
        except (OSError, ValueError, TypeError, KeyError):
            return None

    # ----- observation is not a command to answer -----

    def _update_self_model(self) -> None:
        action_name = (None if self.last_action is None
                       else NAMES.get(self.last_action,
                                      str(int(self.last_action))))
        op_class = (None if action_name is None
                    else ACTION_TO_CLASS.get(action_name.upper()))
        self.self_model = {
            "step": int(self.step_count),
            "last_action": action_name,
            "last_operator_class": (None if op_class is None
                                    else CLASS_LABELS[op_class]),
            "unresolved_concerns": len(self.unresolved_concerns()),
            "language_tokens": len(self.language.unigram),
            "last_expression": self.last_output,
            "wm_items": len(self._items()),
        }

    def observe(self, key: str, content, tags=(), activation: float = 1.0) -> None:
        old = None
        for item in self._items():
            if item.key == str(key):
                old = item
                break
        if old is not None and old.content != content:
            self._raise_concern(str(key), old.content, content)
        self.wm.add(str(key), content, float(activation), tuple(tags),
                    self.step_count)
        self.step_count += 1

    def _raise_concern(self, key: str, expected, actual, tokens=()) -> None:
        cid = "prediction:" + key
        row = self.concerns.get(cid)
        if row is None:
            self.concerns[cid] = {
                "id": cid, "key": key, "expected": str(expected),
                "actual": str(actual), "tension": 0.5,
                "hits": 1, "created_step": self.step_count,
                "resolved": False, "tokens": list(tokens),
            }
        else:
            row["expected"] = str(expected)
            row["actual"] = str(actual)
            if tokens:
                row["tokens"] = list(tokens)
            row["hits"] = int(row.get("hits", 0)) + 1
            if int(row["hits"]) >= self.concern_habituation_hits:
                row["expected"] = str(actual)
                row["resolved"] = True
                row["resolution"] = "habituated"
                row["resolved_step"] = self.step_count
                self._trim_concerns()
                return
            row["tension"] = min(1.0, float(row["tension"]) + 0.25)
            row["resolved"] = False
        self._trim_concerns()

    def _trim_concerns(self) -> None:
        if len(self.concerns) <= self.concern_capacity:
            return
        rows = list(self.concerns.values())
        rows.sort(key=lambda r: (not bool(r.get("resolved", False)),
                                 float(r.get("tension", 0.0)),
                                 int(r.get("created_step", 0))))
        keep = {str(r.get("id")) for r in rows[-self.concern_capacity:]}
        self.concerns = {k: v for k, v in self.concerns.items() if k in keep}

    def observe_prediction(self, key: str, expected, actual) -> None:
        """Register prediction errors; a correct prediction closes the concern."""
        if expected is None or actual is None:
            return
        cid = "prediction:" + str(key)
        if expected == actual:
            row = self.concerns.get(cid)
            if row is not None and not bool(row.get("resolved", False)):
                row["resolved"] = True
                row["resolved_step"] = self.step_count
                row["expected"] = str(actual)
            return
        self._raise_concern(str(key), expected, actual)

    def unresolved_concerns(self) -> list[dict]:
        return [row for row in self.concerns.values()
                if not bool(row.get("resolved", False))]

    def resolve_concern(self, text: str, resolution: str = "goal_success") -> int:
        """Mark concerns matching a resolved goal text as resolved."""
        needle = str(text or "")
        count = 0
        for row in self.concerns.values():
            if bool(row.get("resolved", False)):
                continue
            if (needle and (needle in str(row.get("actual", ""))
                            or needle in str(row.get("expected", "")))):
                row["resolved"] = True
                row["resolution"] = resolution
                row["resolved_step"] = self.step_count
                count += 1
        return count

    def observe_text(self, text: str) -> None:
        novel = self.language.unseen(text)
        if not novel and text:
            # Rare characters may not tokenize at all; keep the char-level
            # novelty signal so an unknown glyph can still become a concern.
            novel = [ch for ch in str(text)
                     if ch.strip() and ch not in self.language.unigram]
            novel = list(dict.fromkeys(novel))
        self.language.hear(text)
        for token in novel:
            # One concern per unseen token. Using a single "language" key made
            # the unresolved count structurally capped at 1, so CONFLICT_SIGNAL
            # (two concerns) could never fire.
            self._raise_concern(f"language:{token}", text, text,
                                tokens=[token])

    def _items(self):
        return self.wm.items()

    def _top(self):
        items = self._items()
        if not items:
            return None
        best = None
        best_a = -1.0
        for item in items:
            if float(item.activation) > best_a:
                best = item
                best_a = float(item.activation)
        return best

    def _broadcast(self):
        nodes = []
        for item in self._items():
            nodes.append(ContentNode(str(item.key), item.content,
                                     float(item.activation), tuple(item.tags)))
        if not nodes:
            return None
        return self.workspace.compete(nodes)

    def _active(self):
        """Items in the last broadcast, or the top item as a fallback."""
        if self.last_broadcast is not None:
            return list(self.last_broadcast.nodes)
        top = self._top()
        return [] if top is None else [ContentNode(str(top.key), top.content,
                                                   float(top.activation),
                                                   tuple(top.tags))]

    def _uncertainty(self) -> float:
        items = self._items()
        if len(items) <= 1:
            return 0.0
        total = 0.0
        for item in items:
            total += max(0.0, float(item.activation))
        if total <= 0.0:
            return 0.0
        entropy = 0.0
        for item in items:
            p = max(0.0, float(item.activation)) / total
            if p > 0.0:
                entropy -= p * math.log(p)
        return float(entropy / math.log(len(items)))

    def available_actions(self) -> tuple:
        items = self._items()
        top = self._top()
        actions = []
        if items:
            if top is not None and float(top.activation) < 1.0:
                actions.append(MentalAction.ATTEND)
            if top is not None and "appraised" not in top.tags:
                actions.append(MentalAction.APPRAISE)
            if top is not None and float(top.activation) > 0.2:
                actions.append(MentalAction.INHIBIT)
        if top is not None and str(top.content) not in self.episodes:
            actions.append(MentalAction.ENCODE)
        if items and self.episodes:
            actions.append(MentalAction.RETRIEVE)
        if len(items) >= 2:
            actions.append(MentalAction.SIMULATE)
        if self._uncertainty() > 0.0:
            actions.append(MentalAction.MONITOR)
        if self.unresolved_concerns():
            actions.append(MentalAction.RECONCILE)
        if not actions:
            actions.append(MentalAction.MONITOR)
        if (self.enable_express and self.language.has_support()
                and (not self.express_requires_concern
                     or bool(self.unresolved_concerns()))
                and self.step_count - self.last_express_step >= self.express_refractory
                and time.monotonic() - self.last_express_time >= self.express_cooldown_s):
            actions.append(MentalAction.EXPRESS)
        return tuple(actions)

    # ----- mental actions; each is a state transformation, not a response -----

    def _attend(self) -> None:
        for node in self._active():
            for item in self._items():
                if item.key == node.key:
                    item.activation = min(1.0, float(item.activation) + 0.2)

    def _encode(self) -> None:
        for node in self._active():
            key = str(node.content)
            row = self.episodes.get(key)
            if row is None:
                self.episodes[key] = {"content": node.content, "hits": 1,
                                      "tags": tuple(node.tags)}
            else:
                row["hits"] = int(row.get("hits", 0)) + 1

    def _retrieve(self) -> None:
        active = self._active()
        if not active or not self.episodes:
            return
        active_tags = set()
        for node in active:
            active_tags.update(node.tags)
        best = None
        best_overlap = -1
        for key, row in self.episodes.items():
            overlap = len(set(row.get("tags", ())) & active_tags)
            if overlap > best_overlap:
                best = row
                best_overlap = overlap
        if best is not None and best_overlap >= 0:
            item = best["content"]
            self.wm.add(str(item), item, 0.6, tuple(best.get("tags", ())),
                        self.step_count)

    def _appraise(self) -> None:
        for node in self._active():
            for item in self._items():
                if item.key == node.key:
                    tags = set(item.tags)
                    tags.add("appraised")
                    item.tags = tuple(tags)

    def _simulate(self) -> None:
        # Project a copy; no write-back.
        copy.deepcopy(self.wm)
        # A simulation is a read-only operation and may change no observable
        # state; it is included so the action can be selected and learned about.

    def _inhibit(self) -> None:
        for node in self._active():
            for item in self._items():
                if item.key == node.key:
                    item.activation = max(0.0, float(item.activation) * 0.5)

    def _monitor(self) -> None:
        """Metacognitive read-only observation of load and uncertainty."""
        self.last_monitor = {
            "load": len(self._items()),
            "uncertainty": round(self._uncertainty(), 6),
            "broadcast": (0 if self.last_broadcast is None
                          else len(self.last_broadcast.nodes)),
            "concerns": len(self.unresolved_concerns()),
        }

    def _reconcile(self) -> None:
        """Accept the observed state for the highest-tension concern."""
        rows = self.unresolved_concerns()
        if not rows:
            return
        top = rows[0]
        for row in rows[1:]:
            if float(row.get("tension", 0.0)) > float(top.get("tension", 0.0)):
                top = row
        top["expected"] = top.get("actual")
        top["resolved"] = True

    def expression_candidate(self, max_tokens: int = 4) -> str | None:
        """Candidate from concerns/language, never the raw input string."""
        rows = self.unresolved_concerns()
        text = None
        if rows:
            top = rows[0]
            for row in rows[1:]:
                if float(row.get("tension", 0.0)) > float(top.get("tension", 0.0)):
                    top = row
            allowed = top.get("tokens") or ()
            if allowed:
                text = self.language.sample_tokens(allowed, self.rng, max_tokens)
        if text is None:
            text = self.language.sample(self.rng, max_tokens)
        return text

    def _express(self) -> None:
        text = self.expression_candidate()
        self.last_output = text
        if self.last_output is not None:
            self.last_express_step = self.step_count
            self.last_express_time = time.monotonic()

    def _choose_action(self, available):
        acts = [int(a) for a in available]
        if not acts:
            return None
        temp = max(1e-6, float(self.temperature))
        scores = [self.values.value.get(a, 0.0) / temp for a in acts]
        top = max(scores)
        weights = [math.exp(s - top) for s in scores]
        total = sum(weights)
        pick = self.rng.random() * total
        acc = 0.0
        for a, w in zip(acts, weights):
            acc += w
            if pick <= acc:
                return a
        return acts[-1]

    def step(self) -> dict:
        self.step_count += 1
        self.wm.decay(self.step_count)
        self.last_broadcast = self._broadcast()
        self.last_output = None
        before = self._uncertainty()
        concern_before = sum(float(r.get("tension", 0.0))
                             for r in self.unresolved_concerns())
        action = self._choose_action(self.available_actions())
        if action is None:
            return {"step": self.step_count, "action": "idle",
                    "uncertainty_before": round(before, 6),
                    "uncertainty_after": round(before, 6),
                    "workspace_items": len(self._items()),
                    "episodes": len(self.episodes),
                    "broadcast": None, "output": None}
        if action == MentalAction.ATTEND:
            self._attend()
        elif action == MentalAction.ENCODE:
            self._encode()
        elif action == MentalAction.RETRIEVE:
            self._retrieve()
        elif action == MentalAction.APPRAISE:
            self._appraise()
        elif action == MentalAction.SIMULATE:
            self._simulate()
        elif action == MentalAction.INHIBIT:
            self._inhibit()
        elif action == MentalAction.MONITOR:
            self._monitor()
        elif action == MentalAction.RECONCILE:
            self._reconcile()
        elif action == MentalAction.EXPRESS:
            self._express()
        after = self._uncertainty()
        concern_after = sum(float(r.get("tension", 0.0))
                            for r in self.unresolved_concerns())
        prediction_error = ((after - before)
                            + (concern_after - concern_before)
                            + self.action_cost)
        self.values.observe_error(int(action), float(prediction_error))
        self.last_action = MentalAction(int(action))
        self._update_self_model()
        return {
            "step": self.step_count,
            "action": NAMES[self.last_action],
            "uncertainty_before": round(before, 6),
            "uncertainty_after": round(after, 6),
            "workspace_items": len(self._items()),
            "episodes": len(self.episodes),
            "concerns": len(self.unresolved_concerns()),
            "broadcast": (None if self.last_broadcast is None else
                          len(self.last_broadcast.nodes)),
            "output": None,
        }
