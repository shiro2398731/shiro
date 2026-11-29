r"""代谢配置测试（2026-11-29）。

Run: .\.venv\Scripts\python.exe tests\test_metabolism_config.py
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.metabolism_config import DEFAULTS, load  # noqa: E402


def test_default_is_off() -> None:
    p = pathlib.Path("data/state/_metab_cfg_missing.json")
    p.unlink(missing_ok=True)
    assert load(str(p)) == DEFAULTS
    print("       missing config -> default off")


def test_enabled_and_params() -> None:
    p = pathlib.Path("data/state/_metab_cfg_test.json")
    p.write_text(json.dumps({"enabled": True, "cost": 0.005,
                             "recover": 0.002, "fresh": 0.004}), encoding="utf-8")
    m = load(str(p))
    assert m["enabled"] is True
    assert m["cost"] == 0.005 and m["recover"] == 0.002
    assert m["floor"] == DEFAULTS["floor"]
    p.unlink()
    print(f"       enabled config: {m}")


def main() -> int:
    tests = [(n, f) for n, f in sorted(globals().items())
             if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"  PASS  {name}")
        except AssertionError as e:
            failed += 1
            print(f"  FAIL  {name}: {e}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
