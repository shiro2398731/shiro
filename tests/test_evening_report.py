"""Evening report tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.evening_report import build_report  # noqa: E402


def test_report_has_core_sections():
    text = build_report()
    assert "小灯项目系统" in text
    assert "项目历史" in text
    assert "Soak" in text
    assert "一致性" in text
    print("       evening report sections")


if __name__ == "__main__":
    test_report_has_core_sections()
    print("\n1/1 passed")
