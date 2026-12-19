"""Task module registry tests: version, verify, rollback, capacity."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.task_modules import register, verify, load, rollback, capacity  # noqa: E402


def test_registry_versions(tmp_path):
    root = tmp_path / "tasks"
    src = tmp_path / "head.bin"
    src.write_bytes(b"v1-head")
    m1 = register("demo_task", [src], {"dev": ".6"}, root=root)
    assert verify("demo_task", root)
    assert load("demo_task", root=root)["ok"]
    src.write_bytes(b"v2-head")
    m2 = register("demo_task", [src], {"dev": ".7"}, root=root)
    assert load("demo_task", root=root)["version"] == m2["version"]
    old = rollback("demo_task", root=root)
    assert old == m1["version"]
    assert verify("demo_task", root)
    cap = capacity(root)
    assert cap["used_bytes"] > 0 and cap["remaining_bytes"] >= 0
    (root / "demo_task" / "versions" / m1["version"] / "head.bin").write_bytes(b"bad")
    assert not verify("demo_task", root)
    assert load("demo_task", fallback="base", root=root)["id"] == "base"
    print("       task registry versions/rollback/capacity/fallback")


if __name__ == "__main__":
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        test_registry_versions(pathlib.Path(d))
    print("\n1/1 passed")
