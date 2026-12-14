"""Goal provenance report tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.goal_sources import compute  # noqa: E402


def test_sources_and_ready_projects():
    rows = [
        {"text": "晨跑", "source": "input", "success": False},
        {"text": "晨跑", "source": "input", "success": False},
        {"text": "晨跑", "source": "input", "success": True},
        {"text": "记住约定", "source": "memory", "success": False},
        {"text": "旧目标", "success": False},
    ]
    r = compute(rows)
    assert r["sources"] == {"input": 3, "memory": 1, "unknown": 1}
    assert r["allowed_goals"] == 3
    assert r["ready_projects"] == [
        {"text": "晨跑", "source": "input", "attempts": 3}]
    print("       goal sources and ready projects")


if __name__ == "__main__":
    test_sources_and_ready_projects()
    print("\n1/1 passed")
