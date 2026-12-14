"""Evening acceptance tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.evening_acceptance import evaluate  # noqa: E402


def test_acceptance_passes_clean_run():
    r = evaluate({"ok": True}, {"ok": True},
                 {"health_failures_real": 0, "project_ticks": 0,
                  "stale": False})
    assert r["ok"] is True
    print("       acceptance passes clean run")


def test_acceptance_flags_real_failure():
    r = evaluate({"ok": True}, {"ok": True},
                 {"health_failures_real": 1, "project_ticks": 0,
                  "stale": False})
    assert r["ok"] is False
    assert r["checks"]["no_real_health_failures"] is False
    print("       acceptance flags real failure")


if __name__ == "__main__":
    test_acceptance_passes_clean_run()
    test_acceptance_flags_real_failure()
    print("\n2/2 passed")
