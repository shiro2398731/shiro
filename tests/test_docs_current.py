"""Current-docs consistency tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.docs_audit import audit  # noqa: E402


def test_current_docs_have_no_stale_wording():
    result = audit()
    assert result["ok"], result["errors"]
    assert result["checked"] >= 20
    print("       current docs wording audit")


if __name__ == "__main__":
    test_current_docs_have_no_stale_wording()
    print("\n1/1 passed")
