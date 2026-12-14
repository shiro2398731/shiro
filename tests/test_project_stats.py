"""Project statistics tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.project_stats import compute  # noqa: E402


def test_stats_counts_and_meta_themes():
    rows = [
        {"text": "喝点水", "status": "completed", "goals": 2,
         "source": "input",
         "stages": [{"text": "喝点水", "success": True, "reward": 0.01}]},
        {"text": "喝点水", "status": "abandoned", "goals": 3,
         "source": "input",
         "stages": [{"text": "喝点水", "success": False, "reward": -0.01}]},
        {"text": "我在把晚安呀做成", "status": "completed", "goals": 3,
         "stages": []},
    ]
    s = compute(rows)
    assert s["total"] == 3
    assert s["completed"] == 2
    assert s["abandoned"] == 1
    assert s["distinct_themes"] == 2
    assert s["meta_theme_count"] == 1
    assert s["completion_rate"] == 0.667
    assert s["stages_total"] == 2
    assert s["stage_success_rate"] == 0.5
    assert s["source_counts"] == {"input": 2, "unknown": 1}
    print("       project stats counts and meta themes")


if __name__ == "__main__":
    test_stats_counts_and_meta_themes()
    print("\n1/1 passed")
