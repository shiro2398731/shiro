"""P2 health check tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.p2_health import check  # noqa: E402


def test_health_stale_and_fresh():
    assert check(10.0, 90.0)["ok"] is True
    r = check(120.0, 90.0)
    assert r["ok"] is False
    assert r["reason"] == "status_stale"
    print("       P2 health stale/fresh")


if __name__ == "__main__":
    test_health_stale_and_fresh()
    print("\n1/1 passed")
