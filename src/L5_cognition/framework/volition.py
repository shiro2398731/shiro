"""Optional volition policy: input is a perturbation, not a command."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Volition:
    reply_threshold: float = 0.6
    input_base: float = 0.2
    question_bonus: float = 0.45
    tension_gain: float = 0.6
    concern_gain: float = 0.2

    def urgency(self, text: str, tension: float = 0.0,
                concerns: int = 0) -> float:
        text = str(text or "")
        question = any(q in text for q in
                       ("吗", "?", "？", "什么", "怎么", "哪"))
        u = self.input_base
        if question:
            u += self.question_bonus
            u += min(1.0, max(0.0, float(tension))) * self.tension_gain
            u += min(4, max(0, int(concerns))) * self.concern_gain
        else:
            # A statement is not a request. High tension alone must not turn
            # it into a command to answer.
            u += min(1.0, max(0.0, float(tension))) * 0.15
            u += min(4, max(0, int(concerns))) * 0.05
        return min(1.0, u)

    def should_reply(self, urgency: float) -> bool:
        return float(urgency) >= self.reply_threshold
