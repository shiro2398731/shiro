"""Input bridge tests."""
from __future__ import annotations

import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.feed_input import validate_phrase, write_phrase  # noqa: E402


def test_input_phrase_validation_and_write():
    assert validate_phrase("整理桌面") == "整理桌面"
    try:
        validate_phrase("今天累吗")
    except ValueError:
        pass
    else:
        raise AssertionError("question should be rejected")
    with tempfile.TemporaryDirectory() as d:
        path = pathlib.Path(d) / "input.txt"
        write_phrase("整理桌面", path)
        assert path.read_text(encoding="utf-8") == "整理桌面"
    print("       input phrase validation and write")


if __name__ == "__main__":
    test_input_phrase_validation_and_write()
    print("\n1/1 passed")
