"""Ensure every passing catalog task is either a service branch, a registry head, or explicitly dependent."""
from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.capability_catalog import list_tasks  # noqa: E402
from src.L5_cognition import task_service as svc  # noqa: E402


def test_pass_tasks_aligned():
    src = (ROOT / "src/L5_cognition/task_service.py").read_text(encoding="utf-8")
    branches = set(re.findall(r'task_id == "([^"]+)"', src))
    passing = {t["id"] for t in list_tasks() if t["status"] == "pass"}
    covered = branches | set(svc.SELF_CONTAINED) | set(svc.DEPENDENT)
    missing = passing - covered
    assert not missing, ("passing tasks not wired", sorted(missing))
    print("       pass tasks wired:", len(passing))


if __name__ == "__main__":
    test_pass_tasks_aligned()
    print("\n1/1 passed")
