"""Tests for read-only P2 resource alert policy (no live P2 changes)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_resource_observe import compute_alert  # noqa: E402


def test_alert_green_warning_critical_boundaries():
    assert compute_alert(7.54, 13.31, True)["level"] == "green"
    assert compute_alert(9.99, 8.01, True)["level"] == "green"
    w = compute_alert(11.71, 8.59, True)
    assert w["level"] == "warning" and "p2_ws>=10GB_or_os_free<=8GB" in w["reasons"]
    assert compute_alert(9.99, 8.0, True)["level"] == "warning"
    assert compute_alert(10.0, 20.0, True)["level"] == "warning"
    assert compute_alert(14.23, 6.31, True)["level"] == "warning"
    c1 = compute_alert(16.0, 20.0, True)
    assert c1["level"] == "critical" and "p2_ws>=16GB" in c1["reasons"]
    c2 = compute_alert(2.0, 4.0, True)
    assert c2["level"] == "critical" and "os_free<=4GB" in c2["reasons"]
    c3 = compute_alert(2.0, 20.0, False)
    assert c3["level"] == "critical" and "p2_health_not_ok" in c3["reasons"]
    print("alert policy boundary test passed")


if __name__ == "__main__":
    test_alert_green_warning_critical_boundaries()
