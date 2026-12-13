"""P2 reload handoff request tests."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.runtime.process_2_mind import _reload_requested  # noqa: E402

PATH = ROOT / "data/state/p2.reload_request"


def test_reload_request_build_mismatch():
    PATH.parent.mkdir(parents=True, exist_ok=True)
    PATH.write_text(json.dumps({"build": "old-build"}), encoding="utf-8")
    try:
        assert _reload_requested("new-build") is True
        assert _reload_requested("old-build") is False
    finally:
        PATH.unlink(missing_ok=True)
    print("       reload request honors build mismatch")


if __name__ == "__main__":
    test_reload_request_build_mismatch()
    print("\n1/1 passed")
