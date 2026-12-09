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
import math
import random
from enum import IntEnum

from .action_values import ActionValues
from .coalition import CoalitionWorkspace, ContentNode
from .working_memory import WorkingMemory


class MentalAction(IntEnum):
    ATTEND = 0
    ENCODE = 1
    RETRIEVE = 2
    APPRAISE = 3
    SIMULATE = 4
    INHIBIT = 5
    EXPRESS = 6


NAMES = {
    MentalAction.ATTEND: "attend",
    MentalAction.ENCODE: "encode",
    MentalAction.RETRIEVE: "retrieve",
    MentalAction.APPRAISE: "appraise",
    MentalAction.SIMULATE: "simulate",
    MentalAction.INHIBIT: "inhibit",
    MentalAction.EXPRESS: "express",
}


class CognitiveCycle:
    """A minimal, optional cognitive layer; it never renders text."""

    def __init__(self, capacity: int = 16, seed: int = 0,
                 enable_express: bool = False):
        self.wm = WorkingMemory(capacity=capacity)
        self.workspace = CoalitionWorkspace()
        self.values = ActionValues(
            [MentalAction.ATTEND, MentalAction.ENCODE, MentalAction.RETRIEVE,
             MentalAction.APPRAISE, MentalAction.SIMULATE, MentalAction.INHIBIT],
            alpha=0.2, explore=0.2)
        self.episodes: dict[str, dict] = {}
        self.step_count = 0
        self.rng = random.Random(seed)
        self.enable_express = bool(enable_express)
        self.last_action: MentalAction | None = None
        self.last_output = None

    # ----- observation is not a command to answer -----

    def observe(self, key: str, content, tags=(), activation: float = 1.0) -> None:
        self.wm.add(str(key), content, float(activation), tuple(tags),
                    self.step_count)
        self.step_count += 1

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
        actions = [MentalAction.ATTEND, MentalAction.ENCODE,
                   MentalAction.RETRIEVE, MentalAction.APPRAISE,
                   MentalAction.SIMULATE, MentalAction.INHIBIT]
        if self.enable_express:
            actions.append(MentalAction.EXPRESS)
        return tuple(actions)

    # ----- mental actions; each is a state transformation, not a response -----

    def _attend(self) -> None:
        top = self._top()
        if top is not None:
            top.activation = min(1.0, float(top.activation) + 0.2)

    def _encode(self) -> None:
        top = self._top()
        if top is None:
            return
        key = str(top.content)
        row = self.episodes.get(key)
        if row is None:
            self.episodes[key] = {"content": top.content, "hits": 1,
                                  "tags": tuple(top.tags)}
        else:
            row["hits"] = int(row.get("hits", 0)) + 1

    def _retrieve(self) -> None:
        top = self._top()
        if top is None or not self.episodes:
            return
        best = None
        best_overlap = -1
        for key, row in self.episodes.items():
            overlap = len(set(row.get("tags", ())) & set(top.tags))
            if overlap > best_overlap:
                best = row
                best_overlap = overlap
        if best is not None and best_overlap >= 0:
            item = best["content"]
            self.wm.add(str(item), item, 0.6, tuple(best.get("tags", ())),
                        self.step_count)

    def _appraise(self) -> None:
        top = self._top()
        if top is None:
            return
        tags = set(top.tags)
        tags.add("appraised")
        top.tags = tuple(tags)

    def _simulate(self) -> None:
        # Project a copy; no write-back.
        copy.deepcopy(self.wm)
        # A simulation is a read-only operation and may change no observable
        # state; it is included so the action can be selected and learned about.

    def _inhibit(self) -> None:
        top = self._top()
        if top is not None:
            top.activation = max(0.0, float(top.activation) * 0.5)

    def step(self) -> dict:
        self.step_count += 1
        self.wm.decay(self.step_count)
        before = self._uncertainty()
        action = self.values.choose(self.available_actions(), self.rng)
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
        after = self._uncertainty()
        reward = before - after
        self.values.observe(int(action), float(reward))
        self.last_action = MentalAction(int(action))
        self.last_output = None
        return {
            "step": self.step_count,
            "action": NAMES[self.last_action],
            "uncertainty_before": round(before, 6),
            "uncertainty_after": round(after, 6),
            "workspace_items": len(self._items()),
            "episodes": len(self.episodes),
            "output": None,
        }
