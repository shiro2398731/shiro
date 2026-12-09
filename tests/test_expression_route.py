"""Expression routing contract tests (2026-12-09)."""
from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
P2 = (ROOT / "src/runtime/process_2_mind.py").read_text(encoding="utf-8")
P4 = (ROOT / "src/runtime/process_4_voice.py").read_text(encoding="utf-8")


def test_p2_uses_l6_input_and_l5_expression():
    assert '"l6.text.signal"' in P2
    assert '"l5.expression"' in P2
    print("       P2 hears l6.text.signal, publishes l5.expression")


def test_p4_has_no_local_cognitive_cycle():
    assert '"l5.expression"' in P4
    assert "CognitiveCycle(" not in P4
    print("       P4 only renders l5.expression")


if __name__ == "__main__":
    test_p2_uses_l6_input_and_l5_expression()
    test_p4_has_no_local_cognitive_cycle()
    print("\n2/2 passed")
