"""Input bridge read/consume tests."""
from __future__ import annotations

import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.runtime.process_2_mind import _read_input_bridge  # noqa: E402


def test_input_bridge_reads_and_consumes():
    with tempfile.TemporaryDirectory() as d:
        path = pathlib.Path(d) / "input.txt"
        path.write_text("整理桌面", encoding="utf-8")
        assert _read_input_bridge(path) == "整理桌面"
        assert not path.exists()
        assert _read_input_bridge(path) == ""
    print("       input bridge reads and consumes")


if __name__ == "__main__":
    test_input_bridge_reads_and_consumes()
    print("\n1/1 passed")
