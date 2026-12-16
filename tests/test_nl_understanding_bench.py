"""NL understanding baseline tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.nl_understanding_bench import run  # noqa: E402


def test_baseline_shape():
    result = run()
    assert result["llm_used"] is False
    assert result["total"] > 0
    assert result["pass"] <= result["total"]
    print("       non-LLM baseline shape")


if __name__ == "__main__":
    test_baseline_shape()
    print("\n1/1 passed")
