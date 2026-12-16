"""Self note bridge tests."""
from __future__ import annotations

import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.feed_self_note import validate_phrase, write_phrase  # noqa: E402


def test_self_note_phrase_validation_and_write():
    assert validate_phrase("看懂FFmpeg") == "看懂FFmpeg"
    try:
        validate_phrase("我在把项目做成")
    except ValueError:
        pass
    else:
        raise AssertionError("self-narrative should be rejected")
    with tempfile.TemporaryDirectory() as d:
        path = pathlib.Path(d) / "self.txt"
        write_phrase("看懂FFmpeg", path)
        assert path.read_text(encoding="utf-8") == "看懂FFmpeg"
    print("       self note validation and write")


if __name__ == "__main__":
    test_self_note_phrase_validation_and_write()
    print("\n1/1 passed")
