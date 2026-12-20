"""Candidate-only composed DialogueMemory: throttled archive index + short-loop output gate.

NOT imported by live P2 / dialogue.py / process_2_mind.py. Research/review only.
"""
from __future__ import annotations

from .dialogue_index_policy_research import ThrottledArchiveIndexMemory
from .short_loop_research import should_hold_reply


class CandidateSafeDialogueMemory(ThrottledArchiveIndexMemory):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.held_replies = 0
        self.last_hold_reasons = []
        self.last_hold_preview = ""

    def spoke(self, text: str, context: dict | None = None) -> None:
        recent = [str(r.get("text", "")) for r in list(self.turns)[-10:] if r.get("role") == "said"]
        g = should_hold_reply(str(text or "").strip(), recent_texts=recent)
        if g["hold"]:
            self.held_replies += 1
            self.last_hold_reasons = list(g["reasons"])
            self.last_hold_preview = str(text or "")[:80]
            return
        return super().spoke(text, context)
