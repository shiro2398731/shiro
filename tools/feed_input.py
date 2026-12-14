"""Feed one real phrase into P2 as source=input.

Usage:
    python tools/feed_input.py "整理桌面"
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.framework.dialogue import DialogueMemory  # noqa: E402

BRIDGE = ROOT / "data/state/input_from_mom.txt"


def validate_phrase(text: str) -> str:
    phrase = DialogueMemory.goal_phrase(str(text or ""))
    if not phrase:
        raise ValueError("phrase is empty, a question, or self-narrative")
    return phrase


def write_phrase(text: str, path: pathlib.Path = BRIDGE) -> str:
    phrase = validate_phrase(text)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(phrase, encoding="utf-8")
    return phrase


def main() -> int:
    if len(sys.argv) < 2:
        print('usage: python tools/feed_input.py "主题"')
        return 2
    try:
        phrase = write_phrase(sys.argv[1])
    except ValueError as exc:
        print(f"rejected: {exc}")
        return 1
    print(f"queued input phrase: {phrase!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
